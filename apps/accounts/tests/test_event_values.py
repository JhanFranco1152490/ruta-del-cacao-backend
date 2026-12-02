"""Los valores en el historial de cuentas y roles: los roles y las fincas de una cuenta, y el
nombre, el alcance y los permisos de un rol, antes y después."""

import importlib
import uuid

import pytest
from django.apps import apps

from apps.accounts.events import record_account_event
from apps.accounts.models import AccountManagementEvent
from apps.accounts.roles.services import update_role
from apps.accounts.tests.factories import RoleFactory, UserFactory, make_pending_user
from apps.accounts.tests.role_helpers import grant_role, make_producer_owner
from apps.accounts.users.activation import activation_token_generator, confirm_activation
from apps.accounts.users.creation import create_account
from apps.accounts.users.lifecycle import delete_account
from apps.accounts.users.services import set_account_roles
from apps.common.privacy import PRIVACY_POLICY_VERSION
from apps.farms.tests.factories import FarmFactory
from apps.producers.tests.factories import ProducerFactory

pytestmark = pytest.mark.django_db

EventType = AccountManagementEvent.EventType
VIEW_FARM = "farms.view_farm"
ACTOR_MIGRATION = "apps.accounts.migrations.0020_fill_activation_actor"


def _last(event_type):
    return AccountManagementEvent.objects.filter(event_type=event_type).latest("occurred_at")


def test_changing_the_roles_keeps_their_names_before_and_after():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    before = RoleFactory(producer=producer, name="Recolector", permissions=[VIEW_FARM])
    after = RoleFactory(producer=producer, name="Capataz de campo", permissions=[VIEW_FARM])
    employee = grant_role(UserFactory(producer=producer, all_farms=True), before)

    set_account_roles(owner, employee.pk, [after.pk], uuid.uuid4())

    assert _last(EventType.ACCOUNT_ROLES_CHANGED).changes == {
        "roles": {"before": ["Recolector"], "after": ["Capataz de campo"]}
    }


def test_editing_a_role_keeps_what_changed():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    role = RoleFactory(producer=producer, name="Recolector", permissions=[VIEW_FARM])

    update_role(owner, role.pk, {"name": "Recolector de campo"}, uuid.uuid4())

    assert _last(EventType.ROLE_UPDATED).changes == {
        "name": {"before": "Recolector", "after": "Recolector de campo"}
    }


def test_editing_the_permissions_of_a_role_keeps_their_codes():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    role = RoleFactory(producer=producer, permissions=[VIEW_FARM])

    update_role(owner, role.pk, {"permission_codes": [VIEW_FARM, "plots.view_plot"]}, uuid.uuid4())

    assert _last(EventType.ROLE_UPDATED).changes["permissions"] == {
        "before": [VIEW_FARM],
        "after": [VIEW_FARM, "plots.view_plot"],
    }


def _create_employee(owner, role, **scope):
    data = {
        "email": "empleada@example.com",
        "first_name": "Rosa",
        "last_name": "Prueba",
        "document_type": "CC",
        "identity_document": "1090000123",
        "role_ids": [role.pk],
        **scope,
    }
    return create_account(owner, data, uuid.uuid4()).user


def test_a_new_account_keeps_the_roles_and_farms_it_was_created_with():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    role = RoleFactory(producer=producer, name="Recolector", permissions=[VIEW_FARM])
    farm = FarmFactory(producer=producer, name="La Esperanza")

    _create_employee(owner, role, farm_ids=[farm.pk])

    assert _last(EventType.ACCOUNT_CREATED).changes == {
        "roles": {"before": None, "after": ["Recolector"]},
        "farms": {"before": None, "after": ["La Esperanza"]},
    }


def test_a_new_account_that_reaches_every_farm_says_so_instead_of_listing_them():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    role = RoleFactory(producer=producer, name="Recolector", permissions=[VIEW_FARM])
    FarmFactory(producer=producer)

    _create_employee(owner, role, all_farms=True)

    assert _last(EventType.ACCOUNT_CREATED).changes == {
        "roles": {"before": None, "after": ["Recolector"]},
        "all_farms": {"before": None, "after": True},
    }


def test_the_account_of_a_producer_keeps_only_its_role():
    producer = ProducerFactory(email="duena@example.com")

    event = _last(EventType.ACCOUNT_CREATED)

    assert event.producer_ref == producer.pk
    assert event.changes == {"roles": {"before": None, "after": ["Productor"]}}


def test_a_deleted_account_keeps_the_roles_and_farms_it_had():
    producer = ProducerFactory()
    owner = make_producer_owner(producer)
    role = RoleFactory(producer=producer, name="Recolector", permissions=[VIEW_FARM])
    employee = grant_role(UserFactory(producer=producer), role)
    employee.farms.set([FarmFactory(producer=producer, name="La Esperanza")])

    delete_account(owner, employee.pk, uuid.uuid4())

    assert _last(EventType.ACCOUNT_DELETED).changes == {
        "roles": {"before": ["Recolector"], "after": None},
        "farms": {"before": ["La Esperanza"], "after": None},
    }


def test_activating_an_account_records_it_as_the_author():
    user = make_pending_user(producer=ProducerFactory())
    token = activation_token_generator.make_token(user)

    confirm_activation(user, token, "Una frase segura 2026", uuid.uuid4(), PRIVACY_POLICY_VERSION)

    assert _last(EventType.ACCOUNT_ACTIVATED).actor_id == user.pk


def test_the_data_migration_names_who_activated_each_account():
    user = UserFactory(producer=ProducerFactory())
    for event_type in (EventType.ACCOUNT_ACTIVATED, EventType.ACCOUNT_DEACTIVATED):
        record_account_event(event_type, uuid.uuid4(), target_user=user)

    importlib.import_module(ACTOR_MIGRATION).fill_activation_actor(apps, None)

    assert _last(EventType.ACCOUNT_ACTIVATED).actor_id == user.pk
    assert _last(EventType.ACCOUNT_DEACTIVATED).actor_id is None
