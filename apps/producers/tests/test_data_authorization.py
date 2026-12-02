import pytest

from apps.accounts.tests.factories import UserFactory
from apps.common.privacy import PRIVACY_POLICY_VERSION
from apps.producers.models import Producer
from apps.producers.tests.factories import ProducerFactory

from .test_api import VALID_DATA

pytestmark = pytest.mark.django_db

URL = "/api/producers"


@pytest.fixture
def administrator():
    return UserFactory(permissions=["producers.create", "producers.view", "producers.update"])


@pytest.mark.parametrize("value", [None, False])
def test_registering_needs_the_authorization(auth_client, administrator, value):
    body = {key: item for key, item in VALID_DATA.items() if key != "data_authorization"}
    if value is not None:
        body["data_authorization"] = value

    response = auth_client(administrator).post(URL, body, format="json")

    assert response.status_code == 400
    assert "data_authorization" in response.data["fields"]
    assert not Producer.objects.exists()


def test_registering_records_who_authorized_what_and_when(auth_client, administrator):
    response = auth_client(administrator).post(URL, VALID_DATA, format="json")

    assert response.status_code == 201
    assert "data_authorization" not in response.data
    producer = Producer.objects.get()
    assert producer.data_authorization_version == PRIVACY_POLICY_VERSION
    assert producer.data_authorization_by == administrator
    assert producer.data_authorization_at is not None


def test_editing_does_not_take_the_authorization(auth_client, administrator):
    producer = ProducerFactory()

    response = auth_client(administrator).patch(
        f"{URL}/{producer.pk}",
        {"expected_version": producer.version, "data_authorization": True},
        format="json",
    )

    assert response.status_code == 400
    assert "data_authorization" in response.data["fields"]
