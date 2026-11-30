"""Las fotos de evidencia de sanidad en la bitácora de cambios: quién adjuntó o eliminó cada una.
El registro afectado es la actividad, porque una foto eliminada ya no existe."""

from apps.common.contracts.audit_log import (
    AuditSource,
    audit_actions,
    audit_entry,
    audit_events,
)

from .models import HealthEvidenceAuditEvent
from .services.shared import AgriculturalActivity


def events(producer_id, **filters):
    queryset = HealthEvidenceAuditEvent.objects.all()
    return audit_events(queryset, producer_id, record_fields=("activity_ref",), **filters)


def _label(activity) -> str:
    """«Monitoreo fitosanitario del 14/11/2026 · P01»: qué actividad, cuándo se realizó y dónde."""
    if activity is None:
        return "Actividad eliminada"
    day = activity.done_date or activity.scheduled_date
    return f"{activity.get_activity_type_display()} del {day:%d/%m/%Y} · {activity.plot.code}"


def describe(ids):
    found = list(HealthEvidenceAuditEvent.objects.filter(pk__in=ids).select_related("actor"))
    activities = AgriculturalActivity.objects.select_related("plot").in_bulk(
        [event.activity_ref for event in found]
    )
    return [
        audit_entry(
            event,
            "evidence",
            record_id=event.activity_ref,
            record_label=_label(activities.get(event.activity_ref)),
            record_deleted=event.activity_ref not in activities,
            # La foto no tiene campos que cambien: la acción lo dice todo.
            changes=(),
        )
        for event in found
    ]


SOURCE = AuditSource(
    events=events,
    describe=describe,
    actions=audit_actions(
        HealthEvidenceAuditEvent.Action.choices,
        added=(HealthEvidenceAuditEvent.Action.UPLOADED,),
        removed=(HealthEvidenceAuditEvent.Action.DELETED,),
    ),
)
