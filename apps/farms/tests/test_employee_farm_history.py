"""Un empleado que registra una finca queda asignado a ella, y ese cambio de su cuenta queda en el
historial."""

import pytest

from apps.accounts.models import AccountManagementEvent
from apps.accounts.tests.role_helpers import make_delegate, make_producer_owner
from apps.farms.tests.factories import FarmFactory
from apps.producers.tests.factories import ProducerFactory

from .test_api import VALID_DATA

pytestmark = pytest.mark.django_db

FARM_CHANGED = AccountManagementEvent.EventType.ACCOUNT_FARM_CHANGED


@pytest.fixture
def producer():
    return ProducerFactory()


@pytest.fixture
def employee(producer):
    farm = FarmFactory(producer=producer, name="La Primera")
    return make_delegate(producer, ["farms.view_farm", "farms.add_farm"], farm=farm)


def farm_changes():
    return AccountManagementEvent.objects.filter(event_type=FARM_CHANGED)


def new_farm(auth_client, actor, **data):
    response = auth_client(actor).post("/api/farms", {**VALID_DATA, **data}, format="json")
    assert response.status_code in (200, 201), response.data
    return response


def test_the_farm_an_employee_registers_is_added_to_their_account(auth_client, employee):
    new_farm(auth_client, employee, name="La Nueva")

    [event] = farm_changes()
    assert (event.actor, event.target_user) == (employee, employee)
    assert event.producer_ref == employee.producer_id
    assert event.changes == {
        "farms": {"before": ["La Primera"], "after": ["La Nueva", "La Primera"]}
    }


def test_resending_the_same_farm_does_not_record_it_again(auth_client, employee):
    first = new_farm(auth_client, employee, id="7d0b7a2e-3b0c-4a53-9c3e-1d2f0a9b8c11")
    again = new_farm(auth_client, employee, id=first.data["id"])

    assert again.status_code == 200
    assert farm_changes().count() == 1


def test_who_reaches_every_farm_changes_no_account(auth_client, producer):
    new_farm(auth_client, make_producer_owner(producer))

    assert not farm_changes()
