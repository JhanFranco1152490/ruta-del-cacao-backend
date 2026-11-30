"""Completa el productor de los eventos de evidencia que ya existían, desde su actividad. Un
evento cuya actividad ya no existe queda vacío."""

from django.db import migrations
from django.db.models import OuterRef, Subquery


def fill_producer_ref(apps, schema_editor):
    Event = apps.get_model("health", "HealthEvidenceAuditEvent")
    Source = apps.get_model("activities", "AgriculturalActivity")
    producer = Source.objects.filter(pk=OuterRef("activity_ref")).values(
        "plot__farm__producer_id"
    )[:1]
    Event.objects.filter(producer_ref__isnull=True).update(producer_ref=Subquery(producer))


class Migration(migrations.Migration):
    dependencies = [
        ("health", "0008_audit_producer_ref"),
        ("activities", "0001_initial"),
        ("plots", "0001_initial"),
        ("farms", "0001_initial"),
    ]

    operations = [migrations.RunPython(fill_producer_ref, migrations.RunPython.noop)]
