from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import CustomUser


class UzbekAccountLabelsMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {"email": "Email manzili", "username": "Foydalanuvchi nomi", "phone": "Telefon raqami",
                  "password1": "Parol", "password2": "Parolni takrorlang"}
        autocomplete = {"email": "email", "username": "username", "phone": "tel",
                        "password1": "new-password", "password2": "new-password"}
        for name, field in self.fields.items():
            if name in labels:
                field.label = labels[name]
                field.widget.attrs["autocomplete"] = autocomplete[name]
        if "phone" in self.fields:
            self.fields["phone"].widget.attrs.update({"placeholder": "+998 90 123 45 67", "inputmode": "tel"})
        if "username" in self.fields:
            self.fields["username"].help_text = "150 tagacha belgi. Harflar, raqamlar va @/./+/-/_ belgilaridan foydalaning."
        if "password2" in self.fields:
            self.fields["password2"].help_text = "Tasdiqlash uchun parolni yana bir marta kiriting."


class UzbekAuthenticationForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Email yoki parol noto‘g‘ri. Qayta urinib ko‘ring.",
        "inactive": "Bu hisob faol emas.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email manzili"
        self.fields["username"].widget.attrs.update({"autocomplete": "username", "inputmode": "email"})
        self.fields["password"].label = "Parol"


class CustomerSignUpForm(UzbekAccountLabelsMixin, UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("email", "username", "phone", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.CUSTOMER
        if commit:
            user.save()
        return user


class StaffInviteAcceptForm(UzbekAccountLabelsMixin, UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("email", "username", "password1", "password2")
