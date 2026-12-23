from datetime import date
from django.core.management import call_command
from rest_framework.test import APITestCase
from accounts.models import User
from store.models import Book, Promo, Order


class OrderTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.reader = User.objects.get(username="reader")
        cls.manager = User.objects.get(username="manager")
        cls.book = Book.objects.get(title="Герой нашего времени")
        cls.adult = Book.objects.filter(age=18, stock__gt=0).first()

    def setUp(self):
        self.client.force_authenticate(self.reader)
        self.body = dict(recipient="Анна", phone="+79000000000", address="Тестовая, 7",
                         items=[dict(book=self.book.pk, quantity=1)])

    def buy(self, **changes):
        return self.client.post("/api/orders/", {**self.body, **changes}, format="json")

    def move(self, pk, status):
        return self.client.post(f"/api/staff/orders/{pk}/status/", {"status": status})

    def test_guest(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.buy().status_code, 401)

    def test_price_snapshot(self):
        receipt = self.buy(price=1, total=1, status="done",
                           items=[dict(book=self.book.pk, quantity=2, price=1)])
        self.assertEqual(receipt.status_code, 201)
        self.assertEqual(receipt.data["status"], "new")
        self.assertEqual(float(receipt.data["total"]), self.book.price * 2)
        Book.objects.filter(pk=self.book.pk).update(price=1)
        self.assertEqual(Order.objects.get().items.get().price, self.book.price)

    def test_rollback(self):
        stock = self.book.stock
        self.body["items"].append(dict(book=self.adult.pk, quantity=999))
        self.assertEqual(self.buy(code="LIST10").status_code, 400)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, stock)
        self.assertFalse(Order.objects.exists())
        self.assertEqual(Promo.objects.get(code="LIST10").used, 0)

    def test_age(self):
        for birth in [None, date.today()]:
            self.reader.birth_date = birth
            response = self.buy(items=[dict(book=self.adult.pk, quantity=1)])
            self.assertEqual(response.status_code, 400)
            self.assertIn("18", response.data["detail"])
        self.assertFalse(Order.objects.exists())

    def test_duplicate_rows(self):
        self.assertEqual(self.buy(items=self.body["items"] * 2).status_code, 400)

    def test_negative_quantity(self):
        self.body["items"][0]["quantity"] = -1
        self.assertEqual(self.buy().status_code, 400)

    def test_foreign(self):
        pk = self.buy().data["id"]
        self.client.force_authenticate(User.objects.create_user("other"))
        self.assertEqual(self.client.get(f"/api/orders/{pk}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/orders/{pk}/cancel/").status_code, 404)

    def test_reader_forbidden(self):
        pk = self.buy().data["id"]
        self.assertEqual(self.move(pk, "confirmed").status_code, 403)
        self.assertEqual(self.client.get("/api/staff/orders/").status_code, 403)

    def test_invalid_transition(self):
        pk = self.buy().data["id"]
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.move(pk, "done").status_code, 400)
        self.assertEqual(Order.objects.get().status, "new")

    def test_complete_order(self):
        pk = self.buy().data["id"]
        self.client.force_authenticate(self.manager)
        for status in ("confirmed", "shipped", "done"):
            self.assertEqual(self.move(pk, status).data["status"], status)
        self.assertEqual(self.move(pk, "cancelled").status_code, 400)

    def test_cancel_once(self):
        stock = self.book.stock
        pk = self.buy().data["id"]
        path = f"/api/orders/{pk}/cancel/"
        self.assertEqual(self.client.post(path).status_code, 200)
        self.assertEqual(self.client.post(path).status_code, 400)
        self.book.refresh_from_db()
        self.assertEqual(stock, self.book.stock)

    def test_promo_conditions(self):
        for code in ("OLD", "UNKNOWN", "PAGE300"):
            self.assertEqual(self.buy(code=code).status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_discount_limit(self):
        Promo.objects.filter(code="LIST10").update(limit=1)
        self.assertEqual(self.buy(code="list10").data["discount"], "49.00")
        self.assertEqual(self.buy(code="LIST10").status_code, 400)

    def test_promo_recheck(self):
        check = "/api/promo/check/"
        self.assertEqual(self.client.post(check, {"code":"PAGE300","total":1600}).status_code, 200)
        self.assertEqual(self.buy(code="PAGE300", total=1600).status_code, 400)
