from django.contrib import admin
from .models import Author, Publisher, Genre, Book, Promo, Item, Order
from .services import cancel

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


class ItemInline(admin.TabularInline):
    model = Item
    extra = 0
    readonly_fields = ["book", "quantity", "price"]
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["__str__", "recipient", "status", "code", "paid", "created"]
    list_filter = ["status", "created"]
    search_fields = ["user__username", "recipient", "phone", "code"]
    readonly_fields = ["user", "created", "status", "promo", "code", "discount"]
    inlines = [ItemInline]
    actions = ["confirm", "ship", "complete", "return_books"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user").prefetch_related("items")

    @admin.display(description="Итого")
    def paid(self, obj):
        return obj.total

    def move(self, request, queryset, before, after):
        updated = queryset.filter(status=before).update(status=after)
        self.message_user(request, f"Изменено заказов: {updated}")

    @admin.action(description="Подтвердить", permissions=["change"])
    def confirm(self, request, queryset):
        self.move(request, queryset, Order.Status.NEW, Order.Status.CONFIRMED)

    @admin.action(description="Передать в доставку", permissions=["change"])
    def ship(self, request, queryset):
        self.move(request, queryset, Order.Status.CONFIRMED, Order.Status.SHIPPED)

    @admin.action(description="Завершить", permissions=["change"])
    def complete(self, request, queryset):
        self.move(request, queryset, Order.Status.SHIPPED, Order.Status.DONE)

    @admin.action(description="Отменить с возвратом книг", permissions=["change"])
    def return_books(self, request, queryset):
        count = sum(cancel(order, manager=True) for order in queryset)
        self.message_user(request, f"Отменено заказов: {count}")
