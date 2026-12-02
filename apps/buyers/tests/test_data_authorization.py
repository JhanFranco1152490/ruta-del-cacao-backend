import pytest

from apps.accounts.tests.role_helpers import make_producer_owner
from apps.buyers.models import Buyer
from apps.common.privacy import PRIVACY_POLICY_VERSION
from apps.producers.tests.factories import ProducerFactory

from .factories import BuyerFactory, buyer_data

pytestmark = pytest.mark.django_db

URL = "/api/buyers"


@pytest.fixture
def producer():
    return ProducerFactory()


@pytest.fixture
def owner(producer):
    return make_producer_owner(producer)


@pytest.mark.parametrize("value", [None, False])
def test_registering_needs_the_authorization(auth_client, owner, value):
    body = {key: item for key, item in buyer_data().items() if key != "data_authorization"}
    if value is not None:
        body["data_authorization"] = value

    response = auth_client(owner).post(URL, body, format="json")

    assert response.status_code == 400
    assert "data_authorization" in response.data["fields"]
    assert not Buyer.objects.exists()


def test_registering_records_who_authorized_what_and_when(auth_client, owner):
    response = auth_client(owner).post(URL, buyer_data(), format="json")

    assert response.status_code == 201
    assert "data_authorization" not in response.data
    buyer = Buyer.objects.get()
    assert buyer.data_authorization_version == PRIVACY_POLICY_VERSION
    assert buyer.data_authorization_by == owner
    assert buyer.data_authorization_at is not None


def test_editing_does_not_take_the_authorization(auth_client, owner, producer):
    buyer = BuyerFactory(producer=producer)

    response = auth_client(owner).patch(
        f"{URL}/{buyer.pk}",
        {"expected_version": buyer.version, "data_authorization": True},
        format="json",
    )

    assert response.status_code == 400
    assert "data_authorization" in response.data["fields"]
