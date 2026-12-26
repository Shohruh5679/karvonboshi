from django import forms
from django.utils import timezone

from .models import Load


class LoadForm(forms.ModelForm):
    class Meta:
        model = Load
        fields = [
            "origin",
            "destination",
            "cargo_type",
            "weight_kg",
            "volume_m3",
            "body_type",
            "pickup_date",
            "price",
            "currency",
            "payment_type",
            "notes",
            "expires_at",
        ]
        labels = {
            "origin": "Yuklash shahri", "destination": "Yetkazish shahri", "cargo_type": "Yuk turi",
            "weight_kg": "Og‘irlik, kg", "volume_m3": "Hajm, m³", "body_type": "Kerakli avtotransport turi",
            "pickup_date": "Yuklash sanasi", "price": "Taklif etilgan narx", "currency": "Valyuta",
            "payment_type": "To‘lov turi", "notes": "Qo‘shimcha ma’lumot", "expires_at": "E‘lon muddati",
        }
        widgets = {
            "origin": forms.TextInput(attrs={"placeholder": "Masalan, Toshkent"}),
            "destination": forms.TextInput(attrs={"placeholder": "Masalan, Samarqand"}),
            "cargo_type": forms.TextInput(attrs={"placeholder": "Masalan, qurilish materiallari"}),
            "pickup_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "expires_at": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
            "notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Yuklash shartlari va boshqa talablar"}),
        }
        help_texts = {
            "body_type": "Yukingizga mos kuzovni tanlang. Maxsus talablarni izohga yozing.",
            "expires_at": "Toshkent vaqti bo‘yicha. Shu vaqtdan keyin e‘lon yopiladi.",
        }

    def clean_weight_kg(self):
        value = self.cleaned_data["weight_kg"]
        if value <= 0:
            raise forms.ValidationError("Og'irlik musbat bo'lishi kerak.")
        return value

    def clean_price(self):
        value = self.cleaned_data["price"]
        if value <= 0:
            raise forms.ValidationError("Narx musbat bo'lishi kerak.")
        return value

    def clean_volume_m3(self):
        value = self.cleaned_data["volume_m3"]
        if value is not None and value <= 0:
            raise forms.ValidationError("Hajm musbat bo'lishi kerak.")
        return value

    def clean_pickup_date(self):
        value = self.cleaned_data["pickup_date"]
        if value < timezone.localdate():
            raise forms.ValidationError("Yuklash sanasi o'tmishda bo'lishi mumkin emas.")
        return value

    def clean_expires_at(self):
        value = self.cleaned_data["expires_at"]
        if value <= timezone.now():
            raise forms.ValidationError("Amal qilish muddati kelajakda bo'lishi kerak.")
        return value
