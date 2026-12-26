from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def verified_user_required(view_func):
    """Require an authenticated, verified account for non-public actions."""

    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or user.email_verified):
            messages.error(request, "Davom etish uchun avval emailingizni tasdiqlang.")
            return redirect("accounts:login")
        return view_func(request, *args, **kwargs)

    return wrapped
