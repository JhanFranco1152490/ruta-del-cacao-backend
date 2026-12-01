"""Los meses anteriores de La Esperanza: cosechas repartidas hacia atrás, cada una con su lote
fermentado, secado, clasificado, ingresado a bodega y vendido completo. Sin ellas las gráficas por
mes de los indicadores y los reportes por periodo muestran un solo mes.

Ningún lote de la temporada deja existencias, así que no cambia lo que se hace en vivo en bodega ni
en ventas. La calidad, el ingreso y la venta llevan la hora en que se guardan: se hacen hoy con los
servicios de cada app y se corren a su fecha. Se crea una sola vez: si la parcela ya tiene una
cosecha de esos meses, no se toca.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from apps.accounts.models import User
from apps.activities.state import today_in_bogota
from apps.farms.models import Farm
from apps.harvests.models import Harvest
from apps.plots.models import Plot
from apps.quality.models import LotClassification, QualityEvaluation
from apps.sales.models import Sale
from apps.sales.services import create_sale
from apps.warehouse.models import StockEntry, StockExit, Warehouse

from .catalog import (
    DEMO_FARM,
    DEMO_FOREMAN_EMAIL,
    DEMO_PLOT,
    DEMO_QUALITY_EMAIL,
    DEMO_SALES_MANAGER_EMAIL,
    SEASON_SALE_NOTE,
)
from .drying import at_day
from .sales import _buyer, _line, _sale_data
from .warehouse import WAREHOUSE_NAME_NORMALIZED, _stored_lot

# Más atrás que esto solo cosecha la temporada: el resto de la semilla no pasa de un mes.
SEASON_AFTER = timedelta(days=40)


@dataclass(frozen=True)
class SeasonLot:
    harvest_days_ago: int
    green_kg: str
    g1_kg: str
    g2_kg: str
    price_per_kg: int
    buyer_document: str


# De la más antigua a la más reciente, para que los números de venta sigan las fechas.
SEASON = (
    SeasonLot(150, "260", "86.0", "12.8", 16500, "900000001"),
    SeasonLot(118, "340", "110.0", "19.2", 17000, "900000002"),
    SeasonLot(87, "300", "96.0", "18.0", 17800, "900000001"),
    SeasonLot(55, "420", "140.0", "19.6", 18200, "900000003"),
)


def seed_season(owner: User) -> list[str]:
    farm = Farm.objects.filter(producer=owner.producer, name=DEMO_FARM).first()
    warehouse = Warehouse.objects.filter(
        farm=farm, name_normalized=WAREHOUSE_NAME_NORMALIZED
    ).first()
    if warehouse is None:
        return []
    plot = Plot.objects.get(farm=farm, name=DEMO_PLOT)
    before = today_in_bogota() - SEASON_AFTER
    if Harvest.objects.filter(plot=plot, harvest_date__lt=before).exists():
        return []
    foreman, inspector, manager = (
        User.objects.get(email=email)
        for email in (DEMO_FOREMAN_EMAIL, DEMO_QUALITY_EMAIL, DEMO_SALES_MANAGER_EMAIL)
    )
    sold = 0
    for spec in SEASON:
        buyer = _buyer(owner, spec.buyer_document)
        if buyer is None:
            continue
        lot = _stored_lot(
            owner,
            foreman,
            inspector,
            plot,
            warehouse,
            harvest_days_ago=spec.harvest_days_ago,
            grades=(spec.g1_kg, spec.g2_kg),
            weight=Decimal(spec.green_kg),
        )
        if lot is None:
            continue
        lines = [
            _line(lot, "g1", spec.g1_kg, spec.price_per_kg),
            _line(lot, "g2", spec.g2_kg, spec.price_per_kg - 3000),
        ]
        sale = create_sale(manager, _sale_data(farm, buyer, lines, notes=SEASON_SALE_NOTE))
        _move_to_its_month(lot, sale, spec.harvest_days_ago)
        sold += 1
    return [f"Temporada: {sold} lotes de meses anteriores, secados y vendidos"] if sold else []


def _move_to_its_month(lot, sale, harvest_days_ago: int) -> None:
    """El secado termina diez días después de la cosecha: de ahí en adelante, la evaluación y la
    clasificación a los doce días, el ingreso a los trece y la venta a los dieciocho."""

    def after(days: int, hour: int):
        return at_day(harvest_days_ago - days, hour)

    evaluated, classified = after(12, 9), after(12, 11)
    entered, sold = after(13, 8), after(18, 10)
    QualityEvaluation.objects.filter(lot=lot).update(evaluated_at=evaluated, created_at=evaluated)
    LotClassification.objects.filter(lot=lot).update(
        classified_at=classified, created_at=classified
    )
    StockEntry.objects.filter(lot=lot).update(
        entry_date=entered.date(), entered_at=entered, created_at=entered
    )
    Sale.objects.filter(pk=sale.pk).update(sale_date=sold.date(), created_at=sold)
    StockExit.objects.filter(lot=lot).update(exit_date=sold.date(), created_at=sold)
