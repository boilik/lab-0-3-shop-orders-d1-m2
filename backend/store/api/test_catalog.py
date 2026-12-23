from django.core.management import call_command
from rest_framework.test import APITestCase
from accounts.models import User
from store.models import Book


class CatalogTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_guest(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_register_cannot_grant_role(self):
        response = self.client.post("/api/auth/register/", {
            "username": "mira", "password": "Cloudy-5318", "is_staff": True,
        })
        self.assertEqual(response.status_code, 201)
        self.assertFalse(User.objects.get(username="mira").is_staff)

    def test_refresh(self):
        pair = self.client.post("/api/auth/token/", {
            "username": "reader", "password": "Books-demo-2026!",
        }).data
        token = self.client.post("/api/auth/token/refresh/", {"refresh": pair["refresh"]})
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + token.data["access"])
        self.assertEqual(self.client.get("/api/auth/me/").data["role"], "reader")

    def test_cyrillic(self):
        data = self.client.get("/api/books/", {"q": "гЕРоЙ нАШЕГО"}).data
        self.assertEqual(data["results"][0]["title"], "Герой нашего времени")

    def test_pagination(self):
        page = self.client.get("/api/books/?sort=price&page=2").data
        self.assertEqual(page["count"], 25)
        prices = [float(b["price"]) for b in page["results"]]
        self.assertEqual(len(prices), 8)
        self.assertEqual(sorted(prices), prices)

    def test_combined_filters(self):
        b = Book.objects.get(title="Герой нашего времени")
        response = self.client.get("/api/books/", {
            "author": b.authors.first().pk, "genre": b.genre_id, "year": b.year, "age": b.age,
        })
        self.assertIn(b.pk, [row["id"] for row in response.data["results"]])

    def test_reader_cannot_edit(self):
        self.client.force_authenticate(User.objects.get(username="reader"))
        self.assertEqual(self.client.post("/api/staff/books/", {}).status_code, 403)

    def test_staff_patch(self):
        self.client.force_authenticate(User.objects.get(username="manager"))
        b = Book.objects.first()
        response = self.client.patch(f"/api/staff/books/{b.pk}/", {"stock": 11})
        self.assertEqual(response.data["stock"], 11)
