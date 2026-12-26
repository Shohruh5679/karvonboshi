from django.urls import path

from .views import document_download, home

urlpatterns = [
    path("", home, name="verification-home"),
    path("documents/<uuid:document_id>/download/", document_download, name="document-download"),
]
