"""Los parámetros de poscosecha en la bitácora de cambios. Son uno por productor: el registro es el
productor mismo, porque restablecer borra la fila de parámetros."""

from apps.common.contracts.audit_log import (
    KIND_NUMBER,
    AuditSource,
    audit_actions,
    audit_changes,
    audit_entry,
    audit_events,
)

from .models import PostharvestParametersAuditEvent

# En el orden en que se ven en su pantalla: fermentación, secado y alertas del secado.
LABELS = {
    "first_turn_hours": "Primer volteo (horas)",
    "next_turn_hours": "Volteos siguientes, cada (horas)",
    "temperature_min_c": "Temperatura de referencia, mínima (°C)",
    "temperature_max_c": "Temperatura de referencia, máxima (°C)",
    "ph_min": "pH de referencia, mínimo",
    "ph_max": "pH de referencia, máximo",
    "entry_moisture_min_pct": "Humedad de entrada, mínima (%)",
    "entry_moisture_max_pct": "Humedad de entrada, máxima (%)",
    "target_moisture_min_pct": "Humedad meta, mínima (%)",
    "target_moisture_max_pct": "Humedad meta, máxima (%)",
    "estimated_days_min": "Días estimados, mínimo",
    "estimated_days_max": "Días estimados, máximo",
    "slow_stall_min_drop_pct": "Secado lento por estancamiento: baja menos de (puntos)",
    "slow_stall_window_hours": "Secado lento por estancamiento: en (horas)",
    "slow_duration_day": "Secado lento por duración: desde el día",
    "slow_duration_moisture_pct": "Secado lento por duración: con más de (%)",
    "accelerated_day": "Secado acelerado: hasta el día",
    "accelerated_moisture_pct": "Secado acelerado: con menos de (%)",
    "near_target_min_pct": "Próximo a meta, mínima (%)",
    "near_target_max_pct": "Próximo a meta, máxima (%)",
    "overdried_moisture_pct": "Sobresecado: por debajo de (%)",
}
KINDS = dict.fromkeys(LABELS, KIND_NUMBER)


def events(producer_id, **filters):
    queryset = PostharvestParametersAuditEvent.objects.all()
    return audit_events(
        queryset,
        producer_id,
        # El historial apunta al productor, que es a la vez su registro.
        producer_field="producer_id",
        record_fields=("producer_id",),
        **filters,
    )


def describe(ids):
    found = PostharvestParametersAuditEvent.objects.filter(pk__in=ids).select_related("actor")
    return [
        audit_entry(
            event,
            "postharvest_parameters",
            record_id=event.producer_id,
            record_label="Secado y fermentación",
            record_deleted=False,
            changes=audit_changes(
                event.changes,
                changed_fields=event.changed_fields,
                labels=LABELS,
                kinds=KINDS,
            ),
        )
        for event in found
    ]


SOURCE = AuditSource(
    events=events,
    describe=describe,
    actions=audit_actions(PostharvestParametersAuditEvent.Action.choices),
)
