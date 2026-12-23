import json
from pathlib import Path
from datetime import date, timedelta
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from accounts.models import User
from store.models import Author, Publisher, Genre, Book, Promo

CATALOG = Path(__file__).resolve().parents[2] / "books.json"


class Command(BaseCommand):
    help = "Загружает книги, аккаунты и промокоды"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        added = 0
        old_authors, old_genres, old_publishers = set(), set(), set()
        editions = json.loads(CATALOG.read_text(encoding="utf-8"))
        for index, row in enumerate(editions):
            publisher, _ = Publisher.objects.get_or_create(name=row["publisher"])
            genre, _ = Genre.objects.get_or_create(name=row["genre"])
            fields = dict(title=row["title"], publisher=publisher, year=row["year"],
                          genre=genre, description=row["description"], age=row["age"],
                          cover=row["cover"])
            # Ключ старых демонстрационных записей — номер статической обложки.
            # Новая версия сохраняет первичные ключи, остатки и позиции заказов.
            legacy = Book.objects.filter(publisher__name__in=["Рубеж", "Дельта", "Точка"])
            if index < 24:
                book = legacy.filter(cover=f"covers/{index+1}.svg", image="").first()
            else:
                book = legacy.filter(cover="covers/1.svg", image="covers/sample.png").first()
            if book:
                old_authors.update(book.authors.values_list("pk", flat=True))
                old_genres.add(book.genre_id)
                old_publishers.add(book.publisher_id)
                for key, value in fields.items():
                    setattr(book, key, value)
                book.image = ""
                book.save()
            elif Book.objects.filter(cover=row["cover"]).exists():
                continue
            else:
                price = 710 if index == 24 else 490 + (index * 170) % 950
                stock = 26 if index == 24 else 0 if index == 22 else index % 9 + 3
                book = Book.objects.create(**fields, price=price, stock=stock)
                added += 1
            book.authors.set([Author.objects.get_or_create(name=n)[0] for n in row["authors"]])
        for model, ids in [(Author, old_authors), (Genre, old_genres), (Publisher, old_publishers)]:
            model.objects.filter(pk__in=ids, book__isnull=True).delete()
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
