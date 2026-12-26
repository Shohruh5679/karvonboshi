import hashlib

from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import CustomerSignUpForm, StaffInviteAcceptForm, UzbekAuthenticationForm
from .models import EmailVerification, StaffInvite
from .services import accept_invite, register_customer


class UzbekLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = UzbekAuthenticationForm


class UzbekLogoutView(LogoutView):
    pass


@require_http_methods(["GET", "POST"])
def signup(request):
    form = CustomerSignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        register_customer(form, request)
        messages.success(request, "Tasdiqlash havolasi emailingizga yuborildi. Avval emailingizni tasdiqlang.")
        return redirect("accounts:login")
    return render(request, "accounts/signup.html", {"form": form})


@require_http_methods(["GET", "POST"])
@transaction.atomic
def verify_email(request, token):
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    verification = get_object_or_404(EmailVerification.objects.select_for_update(), token=token_digest)
    was_valid = verification.valid
    confirmed = False
    if was_valid and request.method == "POST":
        verification.user.email_verified = True
        verification.user.save(update_fields=["email_verified"])
        verification.used_at = timezone.now()
        verification.save(update_fields=["used_at"])
        confirmed = True
    response = render(request, "accounts/verified.html", {"valid": was_valid, "confirmed": confirmed}, status=200 if was_valid else 410)
    response["Cache-Control"] = "no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response


@require_http_methods(["GET", "POST"])
def accept_staff_invite(request, token):
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    invite = get_object_or_404(StaffInvite.objects.select_related("organization"), token=token_digest)
    if not invite.valid:
        return render(request, "accounts/invite_invalid.html", status=410)
    form = StaffInviteAcceptForm(request.POST or None, initial={"email": invite.email})
    if request.method == "POST" and form.is_valid():
        try:
            accept_invite(
                invite,
                email=form.cleaned_data["email"],
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password1"],
                request=request,
            )
        except ValueError:
            form.add_error(None, "Taklif yaroqsiz yoki muddati tugagan.")
        else:
            messages.success(request, "Akkaunt yaratildi. Endi kirishingiz mumkin.")
            return redirect("accounts:login")
    return render(request, "accounts/invite_accept.html", {"form": form, "invite": invite})
