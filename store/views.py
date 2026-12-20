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
