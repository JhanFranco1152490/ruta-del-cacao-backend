"""La activación la hace la propia cuenta: los eventos ya guardados sin autor lo toman de la cuenta
activada. El de una cuenta que ya no existe sigue sin autor."""

from django.db import migrations
from django.db.models import F


def fill_activation_actor(apps, schema_editor):
    Event = apps.get_model("accounts", "AccountManagementEvent")
    Event.objects.filter(
        event_type="account_activated", actor__isnull=True, target_user__isnull=False
    ).update(actor_id=F("target_user_id"))


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0019_event_changes"),
    ]

    operations = [migrations.RunPython(fill_activation_actor, migrations.RunPython.noop)]
