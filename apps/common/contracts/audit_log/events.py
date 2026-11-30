"""El filtro común de los eventos de un historial: lo que la bitácora une y pagina en la base."""

from collections.abc import Sequence
from datetime import date, datetime, time, timedelta
from functools import reduce
from operator import or_

from django.db.models import Q
from django.utils import timezone


def local_day_bounds(
    date_from: date | None, date_to: date | None
) -> tuple[datetime | None, datetime | None]:
    """El periodo como `[inicio, fin)` en hora de Bogotá: del comienzo del primer día al del día
    siguiente al último. Un lado sin fecha queda abierto."""

    def midnight(day: date) -> datetime:
        return timezone.make_aware(datetime.combine(day, time.min))

    start = midnight(date_from) if date_from is not None else None
    end = midnight(date_to + timedelta(days=1)) if date_to is not None else None
    return start, end


def audit_events(
    queryset,
    producer_id,
    *,
    record_fields: Sequence[str],
    date_from: date | None = None,
    date_to: date | None = None,
    actor_id=None,
    actions: Sequence[str] | None = None,
    record_id=None,
    action_field: str = "action",
    producer_field: str = "producer_ref",
):
    """Los eventos de `queryset` de ese productor que cumplen los filtros, con solo `id`,
    `occurred_at` y `actor_id`: lo que la bitácora une. `record_fields` son las columnas donde el
    historial guarda su registro (con cualquiera basta). Sin acciones en `actions` no queda
    ninguno. No consulta la base."""
    events = queryset.filter(**{producer_field: producer_id})
    start, end = local_day_bounds(date_from, date_to)
    if start is not None:
        events = events.filter(occurred_at__gte=start)
    if end is not None:
        events = events.filter(occurred_at__lt=end)
    if actor_id is not None:
        events = events.filter(actor_id=actor_id)
    if actions is not None:
        events = events.filter(**{f"{action_field}__in": actions})
    if record_id is not None:
        events = events.filter(reduce(or_, (Q(**{name: record_id}) for name in record_fields)))
    return events.values("id", "occurred_at", "actor_id")
