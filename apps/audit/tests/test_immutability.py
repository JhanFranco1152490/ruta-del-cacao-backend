"""Nada de la bitácora se edita ni se elimina: el admin de cada historial que la forma es de solo
lectura, también para el superusuario."""

import pytest
from django.apps import apps
from django.contrib import admin
from django.test import RequestFactory

from apps.accounts.tests.factories import UserFactory
from apps.common.audit import AuditEventBase

pytestmark = pytest.mark.django_db

# El catálogo de la asociación no entra en la bitácora de la unidad productiva: su historial
# también es de solo lectura, pero no lo fija esta prueba.
OUTSIDE_THE_LOG = {"crops.CacaoVarietyAuditEvent"}
# Los que no son un `AuditEventBase`.
OTHER_HISTORIES = ("accounts.AccountManagementEvent", "health.HealthEvidenceAuditEvent")


def histories():
    found = [
        model
        for model in apps.get_models()
        if issubclass(model, AuditEventBase) and model._meta.label not in OUTSIDE_THE_LOG
    ]
    return [*found, *(apps.get_model(label) for label in OTHER_HISTORIES)]


def test_the_log_is_formed_by_eighteen_histories():
    assert len(histories()) == 18


@pytest.mark.parametrize("model", histories(), ids=lambda model: model._meta.label)
def test_the_admin_of_each_history_cannot_add_change_or_delete(model):
    request = RequestFactory().get("/")
    request.user = UserFactory(is_superuser=True, is_staff=True)
    model_admin = admin.site._registry[model]

    assert not model_admin.has_add_permission(request)
    assert not model_admin.has_change_permission(request)
    assert not model_admin.has_delete_permission(request)
