"""Los parámetros de poscosecha en la bitácora: cada valor con su nombre, antes y después."""

from decimal import Decimal

import pytest

from apps.accounts.tests.role_helpers import make_producer_owner
from apps.common.contracts.audit_log import audit_source
from apps.postharvest_parameters.baseline import BASELINE_VALUES
from apps.postharvest_parameters.fields import FIELDS
from apps.postharvest_parameters.models import PostharvestParametersAuditEvent
from apps.postharvest_parameters.services.reset import reset_parameters
from apps.postharvest_parameters.services.save import save_parameters
from apps.producers.tests.factories import ProducerFactory

pytestmark = pytest.mark.django_db

CHANGED = {"overdried_moisture_pct": Decimal("5.5"), "first_turn_hours": 40}


def saved(producer):
    owner = make_producer_owner(producer)
    save_parameters(owner, None, 0, {**BASELINE_VALUES, **CHANGED})
    return owner


def described(action):
    [event] = PostharvestParametersAuditEvent.objects.filter(action=action)
    [entry] = audit_source("postharvest_parameters").describe([event.pk])
    return event, entry


def values_of(entry):
    return [(c.label, c.kind, c.before, c.after) for c in entry.changes]


def test_a_change_shows_each_value_by_its_name_before_and_after():
    producer = ProducerFactory()
    owner = saved(producer)

    _event, entry = described("updated")

    assert (entry.record_type, entry.record_id) == ("postharvest_parameters", producer.pk)
    assert (entry.record_label, entry.record_deleted) == ("Secado y fermentación", False)
    assert (entry.action_label, entry.actor_id) == ("Parámetros actualizados", owner.pk)
    assert values_of(entry) == [
        ("Primer volteo (horas)", "number", 48, 40),
        (
            "Sobresecado: por debajo de (%)",
            "number",
            f"{BASELINE_VALUES['overdried_moisture_pct']:.1f}",
            "5.5",
        ),
    ]


def test_restoring_the_defaults_shows_what_there_was():
    producer = ProducerFactory()
    owner = saved(producer)
    reset_parameters(owner, None, 1)

    _event, entry = described("reset")

    assert entry.action_label == "Parámetros restablecidos a la línea base"
    assert [(c.before, c.after) for c in entry.changes][0] == (40, 48)


def test_every_parameter_has_its_own_name():
    labels = audit_source("postharvest_parameters")
    owner = make_producer_owner(ProducerFactory())
    # Todos distintos de la línea base: el historial los trae todos.
    values = {name: value + 1 for name, value in BASELINE_VALUES.items()}
    save_parameters(owner, None, 0, values)
    [event] = PostharvestParametersAuditEvent.objects.all()

    [entry] = labels.describe([event.pk])

    assert {c.field for c in entry.changes} == set(FIELDS)
    names = [c.label for c in entry.changes]
    assert len(set(names)) == len(FIELDS)
    assert not set(names) & set(FIELDS)


def test_the_events_are_only_those_of_the_producer_and_filter_by_record():
    mine, other = ProducerFactory(), ProducerFactory()
    saved(mine)
    saved(other)
    source = audit_source("postharvest_parameters")
    [event] = PostharvestParametersAuditEvent.objects.filter(producer=mine)

    assert [row["id"] for row in source.events(mine.pk)] == [event.pk]
    assert [row["id"] for row in source.events(mine.pk, record_id=mine.pk)] == [event.pk]
    assert not source.events(mine.pk, record_id=other.pk)
