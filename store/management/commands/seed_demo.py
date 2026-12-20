from datetime import date, timedelta
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from accounts.models import User
from store.models import Author, Publisher, Genre, Book, Promo

TITLES = [
    "Синий час",
    "Дом на мысе",
    "Язык ветра",
    "Глубина резкости",
    "Пятая станция",
    "Карта приливов",
    "Между строк",
    "Письма из мая",
    "Острова сна",
    "Стеклянный лес",
    "Оранжевый свет",
    "Русло реки",
    "Шум дождя",
    "По ту сторону",
    "Небо в январе",
    "Зелёный берег",
    "Северный сад",
    "Вторая луна",
    "Последний поезд",
    "Полярная ночь",
    "Следы на воде",
    "Пыльца",
    "Летний дневник",
    "Линия горизонта",
]
AUTHORS = ["Ирина Волкова","Борис Орлов","Лев Климов","Вера Соколова","Ян Северин","Татьяна Берг","Антон Новик","Яна Лето"]
GENRES = ["Проза", "Путешествия", "Поэзия", "Искусство", "Фантастика", "Детектив"]
BLURBS = [
    "История о доме и людях, которые возвращаются к нему спустя годы.",
    "Записки путешественника о дорогах, маленьких городах и встречах.",
    "Короткие стихотворения о свете, памяти и смене времён года.",
    "Эссе о композиции и взгляде художника на повседневность.",
    "Экспедиция в новый мир меняет представление героев о времени.",
    "В архиве приморского города обнаруживается письмо без подписи.",
]


class Command(BaseCommand):
    help = "Загружает учебную библиотеку, аккаунты и промокоды"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        authors = [Author.objects.get_or_create(name=n)[0] for n in AUTHORS]
        genres = [Genre.objects.get_or_create(name=n)[0] for n in GENRES]
        added = 0
        for i, title in enumerate(TITLES):
            pub, _ = Publisher.objects.get_or_create(name=["Рубеж", "Дельта", "Точка"][i % 3])
            book, created = Book.objects.get_or_create(
                title=title, publisher=pub, year=2020 + i % 5,
                defaults=dict(genre=genres[i % 6], description=BLURBS[i % 6],
                              price=490 + (i * 170) % 950, stock=0 if i == 22 else i % 9 + 3,
                              age=[12, 6, 0, 16, 18][i % 5], cover=f"covers/{i+1}.svg"),
            )
            if created:
                book.authors.add(authors[i % 8])
                if i % 7 == 0:
                    book.authors.add(authors[(i + 1) % 8])
                added += 1
        group, _ = Group.objects.get_or_create(name="Менеджеры")
        group.permissions.set(Permission.objects.filter(
            content_type__app_label="store",
            codename__in=["view_book", "change_book", "view_order", "change_order", "view_item"],
        ))
        for login, password in [("reader", "Books-demo-2026!"), ("manager", "Staff-demo-2026!")]:
            if not User.objects.filter(username=login).exists():
                user = User.objects.create_user(login, password=password,
                                                birth_date=date(1998, 2, 1), is_staff=login == "manager")
                if user.is_staff:
                    user.groups.add(group)
        now = timezone.now()
        for code, kind, value, minimum, days in [
            ("LIST10", "percent", 10, 0, 90), ("PAGE300", "fixed", 300, 1500, 90),
            ("OLD", "fixed", 50, 0, -1),
        ]:
            Promo.objects.get_or_create(code=code, defaults=dict(
                amount=value, kind=kind, minimum=minimum, limit=30,
                starts=now - timedelta(days=5), ends=now + timedelta(days=days),
            ))
        self.stdout.write(f"Добавлено книг: {added}. Всего: {Book.objects.count()}")
