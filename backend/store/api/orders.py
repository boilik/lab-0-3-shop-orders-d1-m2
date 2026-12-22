from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from store.forms import Delivery
from store.models import Item, Order
from store.services import cancel, purchase, OrderError
from .accounts import IsManager
from .catalog import Pages

S = Order.Status
NEXT = {
    S.NEW: [S.CONFIRMED, S.CANCELLED],
    S.CONFIRMED: [S.SHIPPED, S.CANCELLED],
    S.SHIPPED: [S.DONE],
}
ORDERS = Order.objects.prefetch_related("items__book")


class Line(serializers.Serializer):
    book = serializers.IntegerField(min_value=1, max_value=2147483647)
    quantity = serializers.IntegerField(min_value=1, max_value=9999)


class Checkout(serializers.Serializer):
    recipient = serializers.CharField(max_length=120)
    phone = serializers.RegexField(r"^\+?[0-9]{10,15}$", error_messages={
        "invalid": "Введите от 10 до 15 цифр, можно с плюсом в начале.",
    })
    address = serializers.CharField(max_length=250)
    code = serializers.CharField(max_length=30, allow_blank=True, default="")
    items = Line(many=True, allow_empty=False, max_length=100)

    def validate_items(self, items):
        cart = {str(row["book"]): row["quantity"] for row in items}
        if len(cart) != len(items):
            raise ValidationError("Каждая книга должна быть указана один раз.")
        return cart

    def create(self, data):
        cart = data.pop("items")
        code = data.pop("code").upper()
        form = Delivery(data)
        if not form.is_valid():
            raise ValidationError(form.errors)
        try:
            return purchase(self.context["request"].user, form, cart, code)
        except OrderError as error:
            raise ValidationError({"detail": str(error)}) from error


class Position(serializers.ModelSerializer):
    title = serializers.CharField(source="book.title")

    class Meta:
        model = Item
        fields = ["book", "title", "quantity", "price"]


class Receipt(serializers.ModelSerializer):
    items = Position(many=True)
    total = serializers.DecimalField(max_digits=18, decimal_places=2)
    transitions = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["id", "status", "recipient", "address", "phone", "created", "items",
                  "code", "discount", "total", "transitions"]

    def get_transitions(self, order):
        if self.context.get("staff"):
            return NEXT.get(order.status, [])
        return [S.CANCELLED] if order.status == S.NEW else []


class History(generics.ListCreateAPIView):
    pagination_class = Pages

    def get_queryset(self):
        return ORDERS.filter(user=self.request.user)

    def get_serializer_class(self):
        return Checkout if self.request.method == "POST" else Receipt

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(Receipt(serializer.save()).data, status=201)


class OwnOrder(generics.RetrieveAPIView):
    serializer_class = Receipt

    def get_queryset(self):
        return ORDERS.filter(user=self.request.user)


class Cancel(generics.GenericAPIView):
    def post(self, request, pk):
        order = get_object_or_404(Order, user=request.user, pk=pk)
        if not cancel(order):
            raise ValidationError({"detail": "Отменить можно только новый заказ."})
        order.refresh_from_db()
        return Response(Receipt(order).data)


class StaffMixin:
    permission_classes = [IsManager]
    serializer_class = Receipt
    queryset = ORDERS

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "staff": True}


class Queue(StaffMixin, generics.ListAPIView):
    pagination_class = Pages

    def get_queryset(self):
        status = self.request.query_params.get("status")
        if status and status not in S.values:
            raise ValidationError({"status": ["Неизвестный статус."]})
        return ORDERS.filter(status=status) if status else ORDERS


class Inspect(StaffMixin, generics.RetrieveAPIView):
    pass


class Transition(serializers.Serializer):
    status = serializers.ChoiceField(choices=S.choices)


class Move(StaffMixin, generics.GenericAPIView):
    @transaction.atomic
    def post(self, request, pk):
        data = Transition(data=request.data)
        data.is_valid(raise_exception=True)
        target = data.validated_data["status"]
        order = get_object_or_404(Order.objects.select_for_update(), pk=pk)
        if target not in NEXT.get(order.status, []):
            raise ValidationError({"status": [
                f"Нельзя перевести заказ из «{order.get_status_display()}» в «{S(target).label}»."
            ]})
        if target == S.CANCELLED:
            changed = cancel(order, manager=True)
        else:
            changed = Order.objects.filter(pk=pk, status=order.status).update(status=target)
        if not changed:
            raise ValidationError({"detail": "Статус изменился. Обновите заказ."})
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)
