from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import generics, permissions, serializers
from accounts.models import User


class IsManager(permissions.BasePermission):
    message = "Только для сотрудников магазина."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_staff


class Profile(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "role", "birth_date"]
        read_only_fields = ["username"]

    def get_role(self, user):
        return "manager" if user.is_staff else "reader"

    def validate_birth_date(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("Дата рождения не может быть в будущем.")
        return value


class Registration(Profile):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta(Profile.Meta):
        fields = Profile.Meta.fields + ["password"]
        read_only_fields = []

    def validate(self, data):
        validate_user = User(username=data["username"])
        try:
            validate_password(data["password"], validate_user)
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return data

    def create(self, data):
        return User.objects.create_user(**data)


class Register(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Registration


class Me(generics.RetrieveUpdateAPIView):
    serializer_class = Profile
    http_method_names = ["get", "patch", "options"]

    def get_object(self):
        return self.request.user
