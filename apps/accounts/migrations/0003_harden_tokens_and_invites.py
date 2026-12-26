import hashlib

from django.db import migrations, models
from django.utils import timezone


def hash_existing_tokens(apps, schema_editor):
    EmailVerification = apps.get_model("accounts", "EmailVerification")
    StaffInvite = apps.get_model("accounts", "StaffInvite")
    for model in (EmailVerification, StaffInvite):
        for instance in model.objects.exclude(token="").iterator():
            instance.token = hashlib.sha256(instance.token.encode("utf-8")).hexdigest()
            instance.save(update_fields=["token"])


def noop_reverse(apps, schema_editor):
    # Token digests deliberately cannot be reversed.
    pass


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_initial")]

    operations = [
        migrations.AlterField(
            model_name="emailverification",
            name="token",
            field=models.CharField(max_length=64, unique=True),
        ),
        migrations.AlterField(
            model_name="staffinvite",
            name="token",
            field=models.CharField(max_length=64, unique=True),
        ),
        migrations.AddField(
            model_name="staffinvite",
            name="expires_at",
            field=models.DateTimeField(default=timezone.now),
            preserve_default=False,
        ),
        migrations.RunPython(hash_existing_tokens, noop_reverse),
    ]
