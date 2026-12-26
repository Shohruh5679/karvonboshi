from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html

from apps.organizations.services import is_platform_admin

from .models import PrivateDocument, VerificationRequest
from .services import review


@admin.display(description="Hujjatni yuklab olish")
def document_link(document):
    if not document.pk:
        return "—"
    return format_html('<a href="{}">Yuklab olish</a>', reverse("document-download", args=[document.pk]))


class PrivateDocumentInline(admin.TabularInline):
    model = PrivateDocument
    extra = 0
    fields = ("owner", document_link, "mime_type", "size", "created_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ReadOnlyModerationAdmin(admin.ModelAdmin):
    def has_view_permission(self, request, obj=None):
        return is_platform_admin(request.user) and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VerificationRequest)
class VerificationRequestAdmin(ReadOnlyModerationAdmin):
    list_display = ("kind", "owner", "organization", "vehicle", "status", "reviewed_by", "created_at")
    list_filter = ("kind", "status")
    search_fields = ("owner__email", "organization__name", "vehicle__plate_number")
    readonly_fields = ("owner", "organization", "vehicle", "kind", "status", "reviewed_by",
                       "review_note", "created_at", "updated_at")
    inlines = (PrivateDocumentInline,)
    actions = ("approve", "reject")

    def has_review_permission(self, request):
        return self.has_view_permission(request) and is_platform_admin(request.user)

    def _review_selected(self, request, queryset, decision):
        reviewed = 0
        for item in queryset.order_by("pk"):
            try:
                review(request_obj=item, decision=decision, actor=request.user, request=request)
            except (PermissionError, ValueError) as exc:
                self.message_user(request, str(exc), level=messages.ERROR)
            else:
                reviewed += 1
        self.message_user(request, f"{reviewed} ta so'rov ko'rib chiqildi.")

    @admin.action(description="Tanlangan so'rovlarni tasdiqlash", permissions=["review"])
    def approve(self, request, queryset):
        self._review_selected(request, queryset, "approved")

    @admin.action(description="Tanlangan so'rovlarni rad etish", permissions=["review"])
    def reject(self, request, queryset):
        self._review_selected(request, queryset, "rejected")


@admin.register(PrivateDocument)
class PrivateDocumentAdmin(ReadOnlyModerationAdmin):
    list_display = ("id", "owner", "mime_type", "size", "created_at")
    fields = ("request", "owner", document_link, "mime_type", "size", "created_at", "updated_at")
    readonly_fields = fields
