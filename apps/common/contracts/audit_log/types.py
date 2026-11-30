"""Lo que la bitácora y sus fuentes comparten: los tipos de registro, cómo se muestra un cambio
y la forma de una entrada, de una acción y de una fuente."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

# Los tipos de registro de la bitácora, en el orden en que se ofrecen para filtrar.
AUDIT_RECORD_TYPES = (
    "farm",
    "plot",
    "plot_characterization",
    "input",
    "activity",
    "evidence",
    "harvest",
    "lot",
    "facility",
    "fermentation",
    "drying",
    "postharvest_parameters",
    "quality",
    "stock",
    "warehouse",
    "buyer",
    "sale",
    "account",
    "role",
)
RECORD_TYPE_LABELS = {
    "farm": "Finca",
    "plot": "Parcela",
    "plot_characterization": "Ficha de la parcela",
    "input": "Insumo",
    "activity": "Actividad",
    "evidence": "Foto de evidencia",
    "harvest": "Cosecha",
    "lot": "Lote",
    "facility": "Cajón o marquesina",
    "fermentation": "Fermentación",
    "drying": "Secado",
    "postharvest_parameters": "Parámetros",
    "quality": "Calidad",
    "stock": "Existencias",
    "warehouse": "Bodega",
    "buyer": "Comprador",
    "sale": "Venta",
    "account": "Cuenta",
    "role": "Rol",
}

# Por qué un cambio sale sin sus valores.
HIDDEN_PERSONAL = "personal"
HIDDEN_NOT_RECORDED = "not_recorded"

# Lo que no se muestra como valor aunque se sepa que cambió (el polígono de una parcela).
HIDDEN_NOT_SHOWN = "not_shown"
HIDDEN_REASONS = (HIDDEN_PERSONAL, HIDDEN_NOT_RECORDED, HIDDEN_NOT_SHOWN)

# Cómo se muestra un valor.
KIND_TEXT = "text"
KIND_NUMBER = "number"
KIND_DATE = "date"
KIND_DATETIME = "datetime"
KIND_BOOL = "bool"
KINDS = (KIND_TEXT, KIND_NUMBER, KIND_DATE, KIND_DATETIME, KIND_BOOL)

# Lo que no es un valor: 0 y False sí lo son.
EMPTY_VALUES = (None, "")

# Qué le hace una acción a lo registrado: permite filtrar sin elegir antes el tipo de registro.
ACTION_ADDED = "added"
ACTION_CHANGED = "changed"
ACTION_REMOVED = "removed"
ACTION_GROUP_LABELS = {
    ACTION_ADDED: "Registros nuevos",
    ACTION_CHANGED: "Cambios",
    ACTION_REMOVED: "Eliminaciones y anulaciones",
}
ACTION_GROUPS = tuple(ACTION_GROUP_LABELS)


@dataclass(frozen=True)
class AuditChange:
    field: str
    label: str
    kind: str
    # Nulos si el campo es un dato personal o se guardó sin valores (`hidden` dice cuál).
    before: Any
    after: Any
    hidden: str | None = None


@dataclass(frozen=True)
class AuditEntry:
    id: Any
    occurred_at: datetime
    # Sin nombre si la cuenta se eliminó, o si no lo hizo ninguna (`by_system`).
    actor_id: Any | None
    actor_name: str | None
    record_type: str
    record_id: Any
    # Lo que nombra al registro, también si ya se eliminó.
    record_label: str
    record_deleted: bool
    action: str
    action_label: str
    changes: tuple[AuditChange, ...]
    # Lo hizo el sistema como reacción a otro registro, sin una cuenta que lo pidiera.
    by_system: bool = False


@dataclass(frozen=True)
class AuditActor:
    id: Any
    full_name: str
    is_active: bool


@dataclass(frozen=True)
class AuditAction:
    value: str
    label: str
    group: str


@dataclass(frozen=True)
class AuditSource:
    events: Callable[..., Any]
    describe: Callable[[list], list[AuditEntry]]
    actions: tuple[AuditAction, ...]
