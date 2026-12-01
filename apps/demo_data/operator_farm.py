"""El Mirador, la finca del Operario de demostración: lo que su cuenta abre (insumos, labores,
sanidad, cosechas, lotes e infraestructura) con algo que mostrar. Sin esto, quien entra con esa
cuenta solo ve pantallas vacías.

Cada parte revisa si ya está y solo agrega lo que falta. Lo que los servicios no dejan crear en el
pasado se crea hoy y se corre a su fecha.
"""

from datetime import timedelta
from decimal import Decimal

from apps.accounts.models import User
from apps.activities.choices import ActivityType
from apps.activities.models import AgriculturalActivity
from apps.activities.services.complete import complete_activity
from apps.activities.state import today_in_bogota
from apps.facilities.models import PostharvestFacility
from apps.facilities.services.create import create_facility
from apps.farms.models import Farm
from apps.harvests.models import Harvest
from apps.harvests.services.create import create_harvest
from apps.inputs.models import AgriculturalInput, InputMovement
from apps.inputs.services.movements import register_movement
from apps.lots.services.create import create_lot
from apps.plots.models import Plot

from .catalog import (
    DEMO_INPUTS,
    DEMO_OPERATOR_EMAIL,
    OPERATOR_FACILITIES,
    OPERATOR_FARM,
    OPERATOR_PLOT,
)
from .operations import MONITORING, _move_to, _record, _schedule

# Los insumos del catálogo que El Mirador también usa, con lo que tiene en su bodega.
STOCK = {DEMO_INPUTS[1]["name"]: Decimal("160"), DEMO_INPUTS[2]["name"]: Decimal("12")}
HARVEST_KG = Decimal("120")


def seed_operator_farm(owner: User) -> list[str]:
    farm = Farm.objects.filter(producer=owner.producer, name=OPERATOR_FARM).first()
    operator = User.objects.filter(email__iexact=DEMO_OPERATOR_EMAIL).first()
    if farm is None or operator is None:
        return []
    plot = Plot.objects.get(farm=farm, name=OPERATOR_PLOT)
    added = [
        _inputs(owner, farm),
        _facilities(owner, farm),
        _work(owner, operator, plot),
        _harvest_and_lot(owner, operator, plot),
    ]
    parts = [part for part in added if part]
    return [f"{OPERATOR_FARM}: {', '.join(parts)}"] if parts else []


def _inputs(owner: User, farm: Farm) -> str:
    if InputMovement.objects.filter(farm=farm).exists():
        return ""
    for name, quantity in STOCK.items():
        item = AgriculturalInput.objects.get(producer=owner.producer, name=name)
        register_movement(
            owner,
            {
                "kind": InputMovement.Kind.ENTRY,
                "farm_id": farm.pk,
                "input_id": item.pk,
                "quantity": quantity,
                "occurred_on": today_in_bogota() - timedelta(days=20),
                "note": "Compra inicial",
            },
        )
    return "insumos"


def _facilities(owner: User, farm: Farm) -> str:
    created = False
    for definition in OPERATOR_FACILITIES:
        if not PostharvestFacility.objects.filter(farm=farm, name__iexact=definition["name"]):
            create_facility(owner, {**definition, "farm_id": farm.pk})
            created = True
    return "cajón y marquesina" if created else ""


def _work(owner: User, operator: User, plot: Plot) -> str:
    """El monitoreo de hoy, una poda retrasada, un control de malezas hecho y un monitoreo sin
    presencia de hace dos semanas, para el historial de sanidad."""
    if AgriculturalActivity.objects.filter(plot__farm=plot.farm).exists():
        return ""
    _schedule(owner, plot, MONITORING, 0, operator)
    _move_to(_schedule(owner, plot, ActivityType.PRUNING, 0, operator), 2)
    weeds = _schedule(owner, plot, ActivityType.WEED_CONTROL, 0, operator)
    complete_activity(operator, weeds.pk, {"done_date": today_in_bogota(), "inputs": []})
    _move_to(AgriculturalActivity.objects.get(pk=weeds.pk), 6)
    clean = _schedule(owner, plot, MONITORING, 0, owner)
    _record(owner, clean, detections=[], no_presence=True, evaluated=40)
    _move_to(AgriculturalActivity.objects.get(pk=clean.pk), 14)
    return "labores y un monitoreo"


def _harvest_and_lot(owner: User, operator: User, plot: Plot) -> str:
    """Una cosecha reciente conformada en lote, lista para iniciar su fermentación."""
    if Harvest.objects.filter(plot__farm=plot.farm).exists():
        return ""
    harvest, _ = create_harvest(
        owner,
        {
            "plot_id": plot.pk,
            "harvest_date": today_in_bogota() - timedelta(days=4),
            "green_weight_kg": HARVEST_KG,
            "variety_id": plot.characterization.plantings.first().variety_id,
            "collector_id": operator.pk,
            "captured_at": None,
        },
    )
    create_lot(owner, {"harvest_id": harvest.pk})
    return "una cosecha en lote"
