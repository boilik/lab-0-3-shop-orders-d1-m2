from django.contrib import admin
from .models import Author, Publisher, Genre, Book, Promo

admin.site.register([Author, Publisher, Genre, Promo])


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ["title", "genre", "year", "age", "price", "stock"]
    list_filter = ["genre", "age", "publisher"]
    list_editable = ["stock"]
    search_fields = ["title", "authors__name"]
    list_select_related = ["genre"]

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return []
        return ["title", "description", "authors", "publisher", "genre", "year", "age", "price", "image", "cover"]
