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
    cover = models.CharField("Обложка из static", max_length=90, default="covers/1.svg")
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
