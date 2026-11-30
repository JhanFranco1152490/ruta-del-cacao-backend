"""Las fotos de evidencia en la bitácora: quién adjuntó o eliminó una, y de qué actividad."""

import importlib
import uuid
from datetime import date

import pytest
from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.accounts.tests.role_helpers import make_producer_owner
from apps.common.contracts.audit_log import audit_source
from apps.health.models import HealthEvidenceAuditEvent
from apps.health.services.evidence import attach_evidence, delete_evidence
from apps.health.tests.factories import PhytosanitaryMonitoringFactory, done_monitoring
from apps.plots.tests.factories import PlotFactory

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("empty_catalog")]

JPEG = b"\xff\xd8\xff\xe0" + b"foto" * 100
MIGRATION = "apps.health.migrations.0009_fill_audit_producer_ref"


def monitoring_of(plot):
    owner = make_producer_owner(plot.farm.producer)
    activity = done_monitoring(date(2026, 11, 14), plot=plot, assignee=owner)
    return owner, PhytosanitaryMonitoringFactory(activity=activity).activity


def attached(owner, activity):
    evidence, _ = attach_evidence(
        owner,
        activity.pk,
        {
            "id": uuid.uuid4(),
            "file": SimpleUploadedFile("mazorca.jpg", JPEG, content_type="image/jpeg"),
            "captured_at": None,
        },
    )
    return evidence


def entries(producer_id, **filters):
    source = audit_source("evidence")
    ids = [row["id"] for row in source.events(producer_id, **filters)]
    return sorted(source.describe(ids), key=lambda entry: entry.occurred_at)


def test_attaching_and_deleting_a_photo_are_in_the_log():
    plot = PlotFactory()
    owner, activity = monitoring_of(plot)
    delete_evidence(owner, attached(owner, activity).pk)

    uploaded, deleted = entries(plot.farm.producer_id)

    label = f"Monitoreo fitosanitario del 14/11/2026 · {plot.code}"
    assert (uploaded.record_type, uploaded.record_id) == ("evidence", activity.pk)
    assert (uploaded.record_label, uploaded.record_deleted) == (label, False)
    assert (uploaded.action_label, deleted.action_label) == (
        "Evidencia adjuntada",
        "Evidencia eliminada",
    )
    assert uploaded.actor_id == deleted.actor_id == owner.pk
    assert uploaded.changes == deleted.changes == ()


def test_the_events_are_only_those_of_the_producer_and_filter_by_record():
    mine, other = PlotFactory(), PlotFactory()
    owner, activity = monitoring_of(mine)
    attached(owner, activity)
    attached(*monitoring_of(other))

    assert [e.record_id for e in entries(mine.farm.producer_id)] == [activity.pk]
    assert entries(mine.farm.producer_id, record_id=uuid.uuid4()) == []


def test_an_activity_that_no_longer_exists_is_marked_as_deleted():
    producer_id = uuid.uuid4()
    event = HealthEvidenceAuditEvent.objects.create(
        evidence_ref=uuid.uuid4(),
        activity_ref=uuid.uuid4(),
        producer_ref=producer_id,
        action="deleted",
    )

    [entry] = audit_source("evidence").describe([event.pk])

    assert (entry.record_label, entry.record_deleted) == ("Actividad eliminada", True)


def test_the_data_migration_fills_the_producer_of_an_existing_event():
    plot = PlotFactory()
    owner, activity = monitoring_of(plot)
    attached(owner, activity)
    orphan = HealthEvidenceAuditEvent.objects.create(
        evidence_ref=uuid.uuid4(), activity_ref=uuid.uuid4(), action="deleted"
    )
    HealthEvidenceAuditEvent.objects.update(producer_ref=None)

    importlib.import_module(MIGRATION).fill_producer_ref(apps, None)

    refs = dict(HealthEvidenceAuditEvent.objects.values_list("activity_ref", "producer_ref"))
    assert refs == {activity.pk: plot.farm.producer_id, orphan.activity_ref: None}
