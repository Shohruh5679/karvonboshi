from django.conf import settings
from django.core.files.storage import FileSystemStorage, storages


def private_storage():
    if getattr(settings, "PRIVATE_S3_ENABLED", False):
        return storages["private"]
    return FileSystemStorage()
