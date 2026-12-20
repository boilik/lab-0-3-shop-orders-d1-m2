from django.views.decorators.http import require_POST
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect
from accounts.forms import SignupForm
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.db.models import Q
from .models import Author, Genre, Book


def books():
    return Book.objects.select_related("publisher", "genre").prefetch_related("authors")


def detail(request, pk):
    return render(request, "detail.html", {"book": get_object_or_404(books(), pk=pk)})


def catalog(request):
    query = request.GET.get("q", "").strip()[:150]
    result = books()
    if query:
        matching = [a.pk for a in Author.objects.all() if query.casefold() in a.name.casefold()]
        result = result.filter(Q(search__contains=query.casefold()) | Q(authors__in=matching)).distinct()
    for field in ("genre", "year", "authors"):
        value = request.GET.get(field, "")
        if value.isascii() and value.isdigit() and len(value) < 10:
            result = result.filter(**{field: int(value)})
    sort = request.GET.get("sort")
    key = {"cheap": "price", "dear": "-price", "recent": "-year", "title": "title"}.get(sort, "pk")
    page = Paginator(result.order_by(key, "pk") if key != "pk" else result.order_by("pk"), 8)
    return render(request, "catalog.html", {
        "page": page.get_page(request.GET.get("page")),
        "genres": Genre.objects.all(), "authors": Author.objects.all(),
        "years": Book.objects.values_list("year", flat=True).distinct().order_by("-year"),
    })


def signup(request):
    form = SignupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        messages.success(request, "Добро пожаловать на Полку!")
        return redirect("catalog")
    return render(request, "signup.html", {"form": form})


def basket_data(request):
    cart = request.session.get("basket", {})
    rows = []
    for book in Book.objects.filter(pk__in=cart).order_by("pk"):
        quantity = cart[str(book.pk)]
        rows.append({"book": book, "quantity": quantity, "total": book.price * quantity})
    total = sum((row["total"] for row in rows), Decimal("0"))
    return {"rows": rows, "total": total}


def basket(request):
    return render(request, "basket.html", basket_data(request))


@require_POST
def update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    cart = request.session.get("basket", {})
    key = str(pk)
    action = request.POST.get("action")
    value = request.POST.get("quantity", "")
    if action == "remove":
        cart.pop(key, None)
    elif not (value.isascii() and value.isdigit() and len(value) <= 6 and int(value) > 0):
        messages.error(request, "Укажите целое количество от 1 до 999999.")
    else:
        count = int(value) + (cart.get(key, 0) if action != "replace" else 0)
        if count > book.stock:
            messages.error(request, f"Доступно только {book.stock} шт. Количество не изменилось.")
        else:
            cart[key] = count
            messages.success(request, "Корзина обновлена.")
    request.session["basket"] = cart
    if not cart:
        request.session.pop("promo", None)
    return redirect("basket")
