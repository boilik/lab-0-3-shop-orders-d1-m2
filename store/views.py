from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from .models import Book


def books():
    return Book.objects.select_related("publisher", "genre").prefetch_related("authors")


def detail(request, pk):
    return render(request, "detail.html", {"book": get_object_or_404(books(), pk=pk)})


def catalog(request):
    page = Paginator(books().order_by("pk"), 8).get_page(request.GET.get("page"))
    return render(request, "catalog.html", {"page": page})
