"""La cuenta del Operario de El Mirador con la semilla: cada pantalla que su rol abre tiene algo
que mostrar, y solo de su finca.

Llama a la semilla directamente y no al comando, para que corra también en Windows."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.demo_data.catalog import DEMO_OPERATOR_EMAIL, OPERATOR_FARM
from apps.demo_data.seed import seed_demo_data
from apps.farms.models import Farm
from apps.harvests.models import Harvest
from apps.inputs.models import InputMovement

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    seed_demo_data()


@pytest.fixture
def operator(auth_client, seeded):
    return auth_client(User.objects.get(email=DEMO_OPERATOR_EMAIL))


def farm():
    return Farm.objects.get(name=OPERATOR_FARM)


def rows(client, url, **params):
    response = client.get(url, params)
    assert response.status_code == 200, response.data
    data = response.json()
    return data["results"] if isinstance(data, dict) and "results" in data else data


def last_month():
    today = timezone.localdate()
    return {"from": str(today - timedelta(days=30)), "to": str(today)}


def test_the_operator_has_pending_work_of_today_and_one_delayed(operator):
    today = str(timezone.localdate())
    pending = rows(operator, "/api/agricultural-activities/pending", through=today)

    dates = [activity["scheduled_date"] for activity in pending]
    assert today in dates
    assert min(dates) < today


def test_the_operator_sees_inputs_with_stock_on_the_farm(operator):
    stocks = rows(operator, "/api/input-stocks", farm=str(farm().pk))

    assert len(stocks) >= 2


def test_the_operator_sees_a_harvest_and_its_lot_ready_to_ferment(operator):
    harvests = rows(operator, "/api/harvests", **last_month())
    lots = rows(operator, "/api/lots")

    assert harvests
    assert [lot["status"] for lot in lots] == ["generated"]


def test_the_operator_sees_the_facilities_of_the_farm(operator):
    facilities = rows(operator, "/api/postharvest-facilities", farm=str(farm().pk))

    assert {facility["facility_type"] for facility in facilities} == {
        "fermentation_box",
        "solar_dryer",
    }


def test_the_operator_has_a_monitoring_in_the_health_history(operator):
    assert rows(operator, "/api/phytosanitary-history", **last_month())


def test_seeding_again_adds_nothing_to_the_operator_farm(seeded):
    def counts():
        return (
            Harvest.objects.filter(plot__farm=farm()).count(),
            InputMovement.objects.filter(farm=farm()).count(),
        )

    before = counts()

    seed_demo_data()

    assert counts() == before
