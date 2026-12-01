"""Lo que cada app ofrece a la bitácora de cambios.

Cada app guarda el historial de sus registros (`AuditEventBase`, y las cuentas el suyo). La
bitácora los junta en una sola lista, de lo más reciente a lo más antiguo. Ninguna app importa de
otra (ver AGENTS.md): cada dueña registra en su `ready()`, por cada tipo de registro suyo, una
fuente con dos funciones:

- `events(producer_id, *, date_from, date_to, actor_id, actions, record_id)`: un queryset de sus
  eventos con solo `id`, `occurred_at` y `actor_id`, para que la bitácora los una y pagine en la
  base;
- `describe(ids)`: los eventos de una página como `AuditEntry`, ya traducidos (nombres en vez de
  ids, etiquetas, datos personales ocultos), nunca modelos.

Con ellas declara las acciones de su historial (`audit_actions`), que se ofrecen para filtrar.
"""

from .events import (
    audit_events,
    local_day_bounds,
)
from .registry import (
    audit_actions,
    audit_actors,
    audit_source,
    register_audit_actors,
    register_audit_source,
)
from .translation import (
    audit_changes,
    audit_entry,
    names_by_id,
    referenced_ids,
)
from .types import (
    ACTION_ADDED,
    ACTION_CHANGED,
    ACTION_GROUP_LABELS,
    ACTION_GROUPS,
    ACTION_REMOVED,
    AUDIT_RECORD_TYPES,
    EMPTY_VALUES,
    HIDDEN_NOT_RECORDED,
    HIDDEN_NOT_SHOWN,
    HIDDEN_PERSONAL,
    HIDDEN_REASONS,
    KIND_BOOL,
    KIND_DATE,
    KIND_DATETIME,
    KIND_NUMBER,
    KIND_TEXT,
    KINDS,
    RECORD_TYPE_LABELS,
    AuditAction,
    AuditActor,
    AuditChange,
    AuditEntry,
    AuditSource,
)

__all__ = [
    "ACTION_ADDED",
    "ACTION_CHANGED",
    "ACTION_GROUPS",
    "ACTION_GROUP_LABELS",
    "ACTION_REMOVED",
    "AUDIT_RECORD_TYPES",
    "AuditAction",
    "AuditActor",
    "AuditChange",
    "AuditEntry",
    "AuditSource",
    "EMPTY_VALUES",
    "HIDDEN_NOT_RECORDED",
    "HIDDEN_NOT_SHOWN",
    "HIDDEN_PERSONAL",
    "HIDDEN_REASONS",
    "KINDS",
    "KIND_BOOL",
    "KIND_DATE",
    "KIND_DATETIME",
    "KIND_NUMBER",
    "KIND_TEXT",
    "RECORD_TYPE_LABELS",
    "audit_actions",
    "audit_actors",
    "audit_changes",
    "audit_entry",
    "audit_events",
    "audit_source",
    "local_day_bounds",
    "names_by_id",
    "referenced_ids",
    "register_audit_actors",
    "register_audit_source",
]
