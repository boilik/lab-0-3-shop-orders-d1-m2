from decimal import Decimal
from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from store.models import Promo
from store.promotions import OrderError, promotion
from .accounts import IsManager


class Estimate(serializers.Serializer):
    code = serializers.CharField(max_length=30)
    total = serializers.DecimalField(max_digits=16, decimal_places=2, min_value=Decimal(0))


class Check(generics.GenericAPIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = Estimate(data=request.data)
        serializer.is_valid(raise_exception=True)
        args = serializer.validated_data
        try:
            promo, discount = promotion(args["code"].upper(), args["total"])
        except OrderError as error:
            raise serializers.ValidationError({"code": [str(error)]}) from error
        return Response({"code": promo.code, "discount": str(discount)})


class Offer(serializers.ModelSerializer):
    limit = serializers.IntegerField(min_value=1, max_value=2147483647)
    minimum = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal(0))
    starts = serializers.DateTimeField(default=timezone.now)

    class Meta:
        model = Promo
        fields = ["id", "code", "kind", "amount", "starts", "ends", "limit",
                  "minimum", "active", "used"]
        read_only_fields = ["active", "used"]

    def validate_code(self, code):
        normalized = code.upper()
        if len(normalized) > 30 or Promo.objects.filter(code=normalized).exists():
            raise serializers.ValidationError("Код уже существует или слишком длинный.")
        return normalized

    def validate(self, data):
        if data["ends"] <= data["starts"]:
            raise serializers.ValidationError({"ends": ["Окончание должно быть позже начала."]})
        if data["kind"] == "percent" and data["amount"] > 100:
            raise serializers.ValidationError({"amount": ["Процент не больше 100."]})
        return data


class Offers(generics.ListCreateAPIView):
    serializer_class = Offer
    permission_classes = [IsManager]
    queryset = Promo.objects.order_by("-pk")


class Disable(generics.GenericAPIView):
    permission_classes = [IsManager]

    def post(self, request, pk):
        promo = get_object_or_404(Promo, pk=pk)
        promo.active = False
        promo.save(update_fields=["active"])
        return Response(Offer(promo).data)
