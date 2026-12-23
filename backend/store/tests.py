from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from accounts.models import User
from .models import Order, Promo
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
        self.assertEqual(Book.objects.count(), 25)

    def test_russian_case(self):
        self.assertContains(self.client.get("/", {"q": "ГЕРОЙ НАШЕГО ВРЕМЕНИ"}), self.book.title)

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


class PurchaseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.reader = User.objects.get(username="reader")
        cls.book = Book.objects.first()
        cls.restricted = Book.objects.filter(age=18).first()
        cls.promo = Promo.objects.get(code="LIST10")
        cls.delivery = dict(recipient="Тест", phone="000", address="Учебный адрес")

    def setUp(self):
        self.client.force_login(self.reader)

    def add(self, book, quantity=1):
        return self.client.post(f"/basket/{book.pk}/", {"quantity": quantity})

    def apply(self, code="LIST10"):
        return self.client.post("/basket/code/", {"code": code}, follow=True)

    def purchase(self):
        return self.client.post("/checkout/", self.delivery, follow=True)

    def test_requires_login(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/checkout/"), "/login/?next=/checkout/")

    def test_quantity_above_stock(self):
        self.add(self.book, 100)
        self.assertFalse(self.client.session.get("basket"))

    def test_checkout_and_snapshot(self):
        self.add(self.book, 2)
        self.apply("list10")
        self.purchase()
        order = Order.objects.get()
        self.assertEqual(order.code, "LIST10")
        self.assertEqual(order.discount, Decimal("98.00"))
        self.assertEqual(order.total, 882)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 1)
        Book.objects.filter(pk=self.book.pk).update(price=890)
        self.assertEqual(order.total, 882)
        self.assertFalse(self.client.session.get("basket"))

    def test_rollback_after_stock_change(self):
        self.add(self.book)
        self.add(self.restricted)
        self.apply()
        Book.objects.filter(pk=self.restricted.pk).update(stock=0)
        self.assertContains(self.purchase(), "Недостаточно")
        self.assertFalse(Order.objects.exists())
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 3)
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.used, 0)
        self.assertEqual(len(self.client.session["basket"]), 2)

    def test_age_missing(self):
        User.objects.filter(pk=self.reader.pk).update(birth_date=None)
        self.add(self.restricted)
        self.assertContains(self.purchase(), "необходима дата рождения")
        self.assertFalse(Order.objects.exists())

    def test_too_young(self):
        User.objects.filter(pk=self.reader.pk).update(birth_date=timezone.localdate() - timedelta(days=6000))
        self.add(self.restricted)
        self.assertContains(self.purchase(), "только с 18 лет")
        self.assertFalse(Order.objects.exists())

    def test_adult(self):
        self.add(self.restricted)
        self.purchase()
        self.assertTrue(Order.objects.exists())

    def test_expired_and_minimum(self):
        self.add(self.book)
        self.assertContains(self.apply("OLD"), "истёк")
        self.assertContains(self.apply("PAGE300"), "Минимальная сумма")
        self.assertContains(self.apply("UNKNOWN"), "не найден")
        self.assertNotIn("promo", self.client.session)

    def test_disabled_and_future(self):
        self.add(self.book)
        Promo.objects.filter(pk=self.promo.pk).update(active=False)
        self.assertContains(self.apply(), "отключён")
        Promo.objects.filter(pk=self.promo.pk).update(active=True, starts=timezone.now()+timedelta(days=1))
        self.assertContains(self.apply(), "ещё не действует")

    def test_fixed_discount_is_capped(self):
        self.add(self.book)
        Promo.objects.filter(code="PAGE300").update(minimum=0, amount=999)
        self.apply("PAGE300")
        self.purchase()
        self.assertEqual(Order.objects.get().total, 0)

    def test_limit_rechecked(self):
        self.add(self.book)
        self.apply()
        Promo.objects.filter(pk=self.promo.pk).update(used=self.promo.limit)
        self.assertContains(self.purchase(), "исчерпан")
        self.assertFalse(Order.objects.exists())

    def test_foreign_order(self):
        self.add(self.book)
        self.purchase()
        order = Order.objects.get()
        self.client.force_login(User.objects.create_user("other"))
        path = f"/orders/{order.pk}/"
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.post(path + "cancel/").status_code, 404)

    def test_cancel_once(self):
        self.add(self.book)
        self.purchase()
        path = f"/orders/{Order.objects.get().pk}/cancel/"
        for _ in range(2):
            self.client.post(path)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 3)

    def test_manager_rights_and_transitions(self):
        self.add(self.book)
        self.purchase()
        order = Order.objects.get()
        url = "/admin/store/order/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(User.objects.get(username="manager"))
        self.assertEqual(self.client.get("/admin/accounts/user/").status_code, 403)
        for action, expected in [("complete", "new"), ("confirm", "confirmed"),
                                 ("ship", "shipped"), ("return_books", "shipped"),
                                 ("complete", "done")]:
            self.client.post(url, {"action": action, "_selected_action": order.pk})
            order.refresh_from_db()
            self.assertEqual(order.status, expected)
