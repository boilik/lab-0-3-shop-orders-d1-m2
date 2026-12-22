from django.db import transaction
from django.db.models import F
from django.utils import timezone
from .models import Book, Item, Order, Promo
from .promotions import OrderError, promotion


def adult(birthday):
    if birthday is None:
        return False
    today = timezone.localdate()
    years = today.year - birthday.year
    return years - ((today.month, today.day) < (birthday.month, birthday.day)) >= 18


@transaction.atomic
def purchase(user, form, cart, code):
    if not cart:
        raise OrderError("Корзина пуста.")
    books = Book.objects.select_for_update().filter(pk__in=cart).order_by("pk")
    if len(books) != len(cart):
        raise OrderError("Состав каталога изменился. Обновите корзину.")
    total = sum(book.price * cart[str(book.pk)] for book in books)
    promo, discount = promotion(code, total, lock=True)
    order = form.save(commit=False)
    order.user = user
    order.promo = promo
    order.code = code
    order.discount = discount
    order.save()
    if promo:
        updated = Promo.objects.filter(pk=promo.pk, used__lt=F("limit")).update(used=F("used") + 1)
        if not updated:
            raise OrderError("Лимит использований промокода исчерпан.")
    for book in books:
        if book.age == 18 and not adult(user.birth_date):
            if user.birth_date is None:
                raise OrderError("Для покупки книг 18+ необходима дата рождения. Укажите её в профиле.")
            raise OrderError("Книги 18+ доступны только с 18 лет.")
        qty = cart[str(book.pk)]
        if qty < 1 or not Book.objects.filter(pk=book.pk, stock__gte=qty).update(stock=F("stock") - qty):
            raise OrderError(f"Недостаточно экземпляров «{book.title}». Проверьте остаток.")
        Item.objects.create(order=order, book=book, price=book.price, quantity=qty)
    return order


@transaction.atomic
def cancel(order, manager=False):
    allowed = [Order.Status.NEW]
    if manager:
        allowed.append(Order.Status.CONFIRMED)
    updated = Order.objects.filter(pk=order.pk, status__in=allowed).update(status=Order.Status.CANCELLED)
    if updated:
        for item in order.items.all():
            Book.objects.filter(pk=item.book_id).update(stock=F("stock") + item.quantity)
    return updated
