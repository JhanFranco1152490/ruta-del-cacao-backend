"""Editar los datos de una cuenta queda en el historial: qué datos cambiaron, nunca sus valores."""

import uuid

import pytest

from apps.accounts.models import AccountManagementEvent
from apps.accounts.system_roles import FOREMAN, get_system_role
from apps.accounts.tests.factories import UserFactory
from apps.accounts.tests.role_helpers import grant_role, make_producer_owner
from apps.accounts.users.services import update_account
from apps.common.contracts.audit_log import audit_source
from apps.farms.tests.factories import FarmFactory
from apps.producers.tests.factories import ProducerFactory

pytestmark = pytest.mark.django_db

EventType = AccountManagementEvent.EventType


@pytest.fixture
def farm():
    return FarmFactory(producer=ProducerFactory())


@pytest.fixture
def owner(farm):
    return make_producer_owner(farm.producer)


@pytest.fixture
def employee(farm):
    account = UserFactory(
        producer=farm.producer,
        farms=[farm],
        email="luis@example.com",
        first_name="Luis",
        identity_document="1090111222",
    )
    return grant_role(account, get_system_role(FOREMAN))


def updates_of(account):
    return AccountManagementEvent.objects.filter(
        target_user=account, event_type=EventType.ACCOUNT_UPDATED
    )


def test_editing_the_data_of_an_account_keeps_which_data_changed(owner, employee):
    update_account(
        owner, employee.pk, {"first_name": "Marta", "email": "marta@example.com"}, uuid.uuid4()
    )

    [event] = updates_of(employee)
    assert (event.actor, event.producer_ref) == (owner, employee.producer_id)
    # Solo los nombres: ni el valor anterior ni el nuevo de un dato personal.
    assert event.changes == {"email": {}, "first_name": {}}


def test_the_log_says_which_data_changed_without_its_values(owner, employee):
    update_account(
        owner, employee.pk, {"email": "marta@example.com", "first_name": "Marta"}, uuid.uuid4()
    )
    [event] = updates_of(employee)

    [entry] = audit_source("account").describe([event.pk])

    assert entry.action_label == "Cuenta actualizada"
    assert [(c.label, c.hidden, c.before, c.after) for c in entry.changes] == [
        ("Nombres", "personal", None, None),
        ("Correo", "personal", None, None),
    ]


def test_sending_what_the_account_already_has_records_nothing(owner, employee):
    data = {
        "first_name": "Luis",
        # Se normaliza igual que al guardar: no es un cambio.
        "email": "luis@EXAMPLE.com",
        "identity_document": "1.090.111.222",
    }

    update_account(owner, employee.pk, data, uuid.uuid4())

    assert not updates_of(employee)


def test_changing_only_where_it_works_is_not_a_change_of_data(owner, employee, farm):
    other = FarmFactory(producer=farm.producer)

    update_account(owner, employee.pk, {"farm_ids": [other.pk]}, uuid.uuid4())

    assert not updates_of(employee)
    assert AccountManagementEvent.objects.filter(
        target_user=employee, event_type=EventType.ACCOUNT_FARM_CHANGED
    ).exists()


def test_a_change_of_data_and_of_farms_leaves_one_event_of_each(owner, employee, farm):
    other = FarmFactory(producer=farm.producer)

    update_account(
        owner, employee.pk, {"last_name": "Rojas", "farm_ids": [other.pk]}, uuid.uuid4()
    )

    [event] = updates_of(employee)
    assert event.changes == {"last_name": {}}
    assert AccountManagementEvent.objects.filter(target_user=employee).count() == 2
