"""Los meses anteriores de La Esperanza en la semilla: sin ellos las gráficas por mes de los
indicadores y los reportes por periodo muestran un solo mes.

Llama a la semilla directamente y no al comando, para que corra también en Windows."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import User
from apps.demo_data.catalog import DEMO_FARM, DEMO_PRODUCER_EMAIL
from apps.demo_data.season import SEASON
from apps.demo_data.seed import seed_demo_data
from apps.harvests.models import Harvest
from apps.lots.models import LotQrCode
from apps.sales.models import Sale
from apps.warehouse.models import StockBalance

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    seed_demo_data()


def season_cutoff():
    """Lo anterior a esta fecha es de la temporada: el resto de la semilla no cosecha tan atrás."""
    return timezone.localdate() - timedelta(days=40)


def season_harvests():
    return Harvest.objects.filter(plot__farm__name=DEMO_FARM, harvest_date__lt=season_cutoff())


def month_of(day):
    return day.year, day.month


def test_the_season_leaves_a_harvest_in_each_of_its_past_months(seeded):
    harvests = season_harvests()

    assert len(SEASON) >= 4
    assert harvests.count() == len(SEASON)
    assert len({month_of(harvest.harvest_date) for harvest in harvests}) == len(SEASON)


def test_the_producer_panel_shows_green_and_dry_kilos_over_several_months(auth_client, seeded):
    today = timezone.localdate()
    owner = User.objects.get(email=DEMO_PRODUCER_EMAIL)

    response = auth_client(owner).get(
        "/api/indicators/producer",
        {"from": str(today - timedelta(days=180)), "to": str(today)},
    )

    assert response.status_code == 200
    months = response.json()["production"]["months"]
    with_both = [month for month in months if float(month["green_kg"]) and float(month["dry_kg"])]
    assert len(with_both) >= len(SEASON)


def test_every_season_lot_was_sold_in_full_and_adds_nothing_to_the_warehouse(seeded):
    lots = season_harvests().values("lot__pk")

    left = StockBalance.objects.filter(lot_id__in=lots).aggregate(kg=Sum("quantity_kg"))["kg"]

    assert left == Decimal("0.0")


def test_the_season_dates_follow_the_process_of_each_lot(seeded):
    for harvest in season_harvests().select_related(
        "lot__drying", "lot__classification", "lot__stock_entry"
    ):
        lot = harvest.lot
        dried_on = timezone.localdate(lot.drying.ended_at)
        classified_on = timezone.localdate(lot.classification.classified_at)
        sale = Sale.objects.get(lines__lot=lot, lines__grade="g1")

        assert harvest.harvest_date < dried_on <= classified_on
        assert classified_on <= lot.stock_entry.entry_date <= sale.sale_date
        assert sale.sale_date < season_cutoff() + timedelta(days=30)
        assert timezone.localdate(sale.created_at) == sale.sale_date
        exits = lot.stock_exits.all()
        assert {each.exit_date for each in exits} == {sale.sale_date}


def test_the_season_sales_come_first_in_the_numbering(seeded):
    sales = Sale.objects.filter(farm__name=DEMO_FARM).order_by("number")

    dates = [sale.sale_date for sale in sales]

    assert dates == sorted(dates)


def test_the_demonstration_qr_code_stays_on_the_lot_sold_today(seeded):
    assert not LotQrCode.objects.filter(lot__pk__in=season_harvests().values("lot__pk")).exists()
    assert LotQrCode.objects.filter(lot__harvest__plot__farm__name=DEMO_FARM).count() == 1


def test_seeding_again_adds_nothing_to_the_season(seeded):
    before = (season_harvests().count(), Sale.objects.count())

    seed_demo_data()

    assert (season_harvests().count(), Sale.objects.count()) == before
