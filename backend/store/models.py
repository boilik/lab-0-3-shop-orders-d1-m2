from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Named(models.Model):
    name = models.CharField("Название", max_length=120, unique=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name


class Author(Named):
    class Meta(Named.Meta):
        verbose_name_plural = "Авторы"


class Publisher(Named):
    class Meta(Named.Meta):
        verbose_name_plural = "Издательства"


class Genre(Named):
    class Meta(Named.Meta):
        verbose_name_plural = "Жанры"


class Book(models.Model):
    title = models.CharField("Название", max_length=160)
    description = models.TextField("Аннотация")
    authors = models.ManyToManyField(Author, verbose_name="Авторы")
    publisher = models.ForeignKey(Publisher, models.PROTECT, verbose_name="Издательство")
    genre = models.ForeignKey(Genre, models.PROTECT, verbose_name="Жанр")
    year = models.PositiveSmallIntegerField("Год")
    age = models.PositiveSmallIntegerField("Возраст", choices=[(n, f"{n}+") for n in (0, 6, 12, 16, 18)])
    image = models.ImageField("Фото", upload_to="covers/", blank=True)
    cover = models.CharField("Обложка из static", max_length=90, default="", blank=True)
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    stock = models.PositiveIntegerField("Остаток", default=0)
    search = models.TextField(editable=False)

    class Meta:
        verbose_name = "книга"
        verbose_name_plural = "Книги"
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gt=0), name="book_positive_price"),
            models.UniqueConstraint(fields=["title", "publisher", "year"], name="book_edition"),
        ]

    def save(self, *args, **kwargs):
        self.search = f"{self.title} {self.description}".casefold()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новый"
        CONFIRMED = "confirmed", "Подтверждён"
        SHIPPED = "shipped", "В доставке"
        DONE = "done", "Выполнен"
        CANCELLED = "cancelled", "Отменён"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="orders")
    promo = models.ForeignKey("Promo", models.PROTECT, blank=True, null=True)
    code = models.CharField("Код", max_length=30, blank=True)
    discount = models.DecimalField("Скидка", max_digits=14, decimal_places=2, default=0)

    @property
    def total(self):
        return sum(item.total for item in self.items.all()) - self.discount

    recipient = models.CharField("Получатель", max_length=120)
    phone = models.CharField("Телефон", max_length=30)
    address = models.CharField("Адрес доставки", max_length=250)
    created = models.DateTimeField("Создан", auto_now_add=True)
    status = models.CharField("Статус", max_length=12, choices=Status.choices, default=Status.NEW)

    class Meta:
        ordering = ["-pk"]
        verbose_name = "заказ"
        verbose_name_plural = "Заказы"

    def __str__(self):
        return f"Заказ №{self.pk}"


class Item(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name="items")
    book = models.ForeignKey(Book, models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name_plural = "Позиции"
        constraints = [models.UniqueConstraint(fields=["order", "book"], name="one_book_per_order")]

    @property
    def total(self):
        return self.quantity * self.price


class Promo(models.Model):
    code = models.CharField("Код", max_length=30, unique=True)
    kind = models.CharField("Тип", max_length=10, choices=[("percent", "%"), ("fixed", "₽")])
    amount = models.DecimalField("Размер", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    starts = models.DateTimeField("Начало", default=timezone.now)
    ends = models.DateTimeField("Окончание")
    limit = models.PositiveIntegerField("Лимит")
    used = models.PositiveIntegerField("Применён", default=0, editable=False)
    minimum = models.DecimalField("Минимум", max_digits=12, decimal_places=2, default=0)
    active = models.BooleanField("Активен", default=True)

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code

    class Meta:
        verbose_name_plural = "Промокоды"
        constraints = [models.CheckConstraint(condition=models.Q(used__lte=models.F("limit")), name="promo_usage_limit")]
