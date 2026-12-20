from io import StringIO
from django.core.management import call_command
from django.test import TestCase
from .models import Book


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.book = Book.objects.first()

    def test_seed_twice(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Book.objects.count(), 24)

    def test_russian_case(self):
        self.assertContains(self.client.get("/", {"q": "СИНИЙ ЧАС"}), self.book.title)

    def test_author_genre_year(self):
        params = dict(authors=self.book.authors.first().pk, genre=self.book.genre_id, year=self.book.year)
        books = self.client.get("/", params).context["page"].object_list
        self.assertEqual(list(books), [self.book])

    def test_pagination(self):
        page = self.client.get("/?page=2&sort=cheap").context["page"]
        self.assertEqual(page.number, 2)
        self.assertEqual(len(page), 8)
        prices = [book.price for book in page]
        self.assertEqual(prices, sorted(prices))

    def test_missing_book(self):
        self.assertEqual(self.client.get("/books/9999/").status_code, 404)

    def test_empty_stock(self):
        book = Book.objects.get(stock=0)
        self.assertContains(self.client.get(f"/books/{book.pk}/"), "Нет в наличии")
