import pytest
from django.core import mail

from apps.accounts.models import PolicyAcceptance
from apps.accounts.tests.factories import UserFactory, make_pending_user
from apps.accounts.tests.helpers import confirm_activation_request, reset_link_params
from apps.accounts.users.activation import send_activation
from apps.common.privacy import PRIVACY_POLICY_VERSION

pytestmark = pytest.mark.django_db

ACCEPTANCE_URL = "/api/auth/privacy-policy/acceptance"
NEW_PASSWORD = "una nueva frase segura 2026"
OLD_VERSION = "0.9"


def activation_link_for(user) -> tuple[str, str]:
    send_activation(user)
    return reset_link_params(mail.outbox[-1])


def accept(client, version=PRIVACY_POLICY_VERSION):
    return client.post(ACCEPTANCE_URL, {"version": version}, format="json")


def test_activating_records_the_acceptance(api_client):
    user = make_pending_user()
    uid, token = activation_link_for(user)

    response = confirm_activation_request(api_client, uid, token, NEW_PASSWORD)

    assert response.status_code == 204
    acceptance = PolicyAcceptance.objects.get(user=user)
    assert acceptance.version == PRIVACY_POLICY_VERSION
    assert acceptance.source == PolicyAcceptance.Source.ACTIVATION
    assert acceptance.accepted_at is not None


def test_activating_without_the_version_is_rejected(api_client):
    user = make_pending_user()
    uid, token = activation_link_for(user)

    response = confirm_activation_request(
        api_client, uid, token, NEW_PASSWORD, policy_version=None
    )

    assert response.status_code == 400
    assert "accepted_policy_version" in response.data["fields"]
    assert not PolicyAcceptance.objects.exists()


def test_an_outdated_version_does_not_consume_the_activation_link(api_client):
    user = make_pending_user()
    uid, token = activation_link_for(user)

    outdated = confirm_activation_request(
        api_client, uid, token, NEW_PASSWORD, policy_version=OLD_VERSION
    )

    assert outdated.status_code == 409
    assert outdated.data["code"] == "policy_version_outdated"
    user.refresh_from_db()
    assert not user.has_usable_password()
    assert confirm_activation_request(api_client, uid, token, NEW_PASSWORD).status_code == 204


def test_a_signed_in_account_accepts_the_current_version(auth_client):
    user = UserFactory()
    client = auth_client(user)

    response = accept(client)

    assert response.status_code == 204
    acceptance = PolicyAcceptance.objects.get(user=user)
    assert acceptance.source == PolicyAcceptance.Source.SESSION


def test_accepting_twice_keeps_the_first_record(auth_client):
    user = UserFactory()
    client = auth_client(user)
    accept(client)
    first = PolicyAcceptance.objects.get(user=user)

    response = accept(client)

    assert response.status_code == 204
    assert PolicyAcceptance.objects.get(user=user).accepted_at == first.accepted_at


def test_an_outdated_version_is_not_recorded(auth_client):
    response = accept(auth_client(UserFactory()), version=OLD_VERSION)

    assert response.status_code == 409
    assert response.data["code"] == "policy_version_outdated"
    assert not PolicyAcceptance.objects.exists()


def test_accepting_needs_a_session(api_client):
    assert accept(api_client).status_code == 401


def test_accepting_needs_csrf(auth_client):
    client = auth_client(UserFactory())
    client.credentials()

    assert accept(client).status_code == 403
    assert not PolicyAcceptance.objects.exists()


def test_the_session_says_whether_the_current_version_was_accepted(auth_client):
    client = auth_client(UserFactory())

    before = client.get("/api/auth/me").data["user"]
    accept(client)
    after = client.get("/api/auth/me").data["user"]

    assert before["policy_accepted"] is False
    assert before["policy_version"] == PRIVACY_POLICY_VERSION
    assert after["policy_accepted"] is True


def test_accepting_an_older_version_does_not_count(auth_client):
    user = UserFactory()
    PolicyAcceptance.objects.create(
        user=user, version=OLD_VERSION, source=PolicyAcceptance.Source.SESSION
    )

    assert auth_client(user).get("/api/auth/me").data["user"]["policy_accepted"] is False
