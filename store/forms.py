from django import forms
from django.utils import timezone
from accounts.models import User
from .models import Order


class Delivery(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["recipient", "phone", "address"]


class BirthDate(forms.ModelForm):
    class Meta:
        model = User
        fields = ["birth_date"]
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean_birth_date(self):
        value = self.cleaned_data["birth_date"]
        if not value or value > timezone.localdate():
            raise forms.ValidationError("Укажите дату рождения не позднее сегодняшней.")
        return value
