from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render

from apps.audit.services import record
from apps.common.decorators import verified_user_required
from apps.organizations.services import is_platform_admin

from .models import PrivateDocument, VerificationRequest


@verified_user_required
def home(request):
    return render(
        request, "verification/home.html", {"requests": VerificationRequest.objects.filter(owner=request.user)}
    )


@verified_user_required
def document_download(request, document_id):
    document = get_object_or_404(PrivateDocument.objects.select_related("request", "owner"), id=document_id)
    is_moderator = is_platform_admin(request.user)
    if document.owner_id != request.user.id and not is_moderator:
        raise Http404
    record(actor=request.user, action="private_document_downloaded", obj=document, request=request)
    response = FileResponse(document.file.open("rb"), as_attachment=True, filename=document.file.name.rsplit("/", 1)[-1])
    response["Cache-Control"] = "private, no-store"
    return response
