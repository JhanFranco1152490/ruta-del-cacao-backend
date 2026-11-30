"""Dónde cada app deja su fuente de la bitácora, y la app de cuentas, las cuentas de un
productor."""

from collections.abc import Callable, Iterable
from typing import Any

from ..sources import SourceRegistry
from .types import (
    ACTION_ADDED,
    ACTION_CHANGED,
    ACTION_REMOVED,
    AUDIT_RECORD_TYPES,
    AuditAction,
    AuditActor,
    AuditSource,
)


def audit_actions(
    choices: Iterable[tuple[str, str]], *, added: Iterable[str] = (), removed: Iterable[str] = ()
) -> tuple[AuditAction, ...]:
    """Las acciones de un historial, en su orden, cada una con su grupo: lo que no registra algo
    nuevo ni quita nada es un cambio."""
    choices = tuple(choices)
    groups = {value: ACTION_ADDED for value in added}
    groups.update({value: ACTION_REMOVED for value in removed})
    unknown = set(groups) - {value for value, _label in choices}
    if unknown:
        raise ValueError(f"El historial no tiene las acciones: {sorted(unknown)}")
    return tuple(
        AuditAction(str(value), str(label), groups.get(value, ACTION_CHANGED))
        for value, label in choices
    )


_sources = SourceRegistry("de la bitácora", AUDIT_RECORD_TYPES)
_actors: Callable[[Any], list[AuditActor]] | None = None


def register_audit_source(record_type: str, source: AuditSource) -> None:
    _sources.register(record_type, source)


def audit_source(record_type: str) -> AuditSource:
    return _sources.get(record_type)


def register_audit_actors(source: Callable[[Any], list[AuditActor]]) -> None:
    """Las cuentas de un productor, que se ofrecen para filtrar por usuario. Las registra la app de
    cuentas."""
    global _actors
    _actors = source


def audit_actors(producer_id) -> list[AuditActor]:
    if _actors is None:
        raise RuntimeError("Ninguna app registró las cuentas de la bitácora.")
    return _actors(producer_id)
