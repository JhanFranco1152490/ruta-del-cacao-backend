"""Las fotos de evidencia de un monitoreo de La Esperanza: el capataz adjunta dos y elimina la que
subió por error, para que la ficha tenga una foto y la bitácora muestre quién adjuntó y quién
eliminó. Son imágenes lisas generadas aquí, a la vista de que no son fotos reales.
"""

import struct
import uuid
import zlib

from django.core.files.base import ContentFile

from apps.accounts.models import User
from apps.health.models import HealthEvidenceAuditEvent, PhytosanitaryMonitoring
from apps.health.services.evidence import attach_evidence, delete_evidence

from .catalog import DEMO_FARM

WIDTH, HEIGHT = 320, 240
KEPT = ("foto-de-prueba-1.png", (86, 125, 70))
DISCARDED = ("foto-de-prueba-2.png", (176, 120, 62))


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def solid_png(color: tuple[int, int, int]) -> bytes:
    """Una imagen PNG de un solo color: cabecera, filas sin filtro y fin."""
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    rows = (b"\x00" + bytes(color) * WIDTH) * HEIGHT
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(rows))
        + _chunk(b"IEND", b"")
    )


def _attach(account: User, activity_id, name: str, color):
    evidence, _ = attach_evidence(
        account,
        activity_id,
        {
            "id": uuid.uuid4(),
            "file": ContentFile(solid_png(color), name=name),
            "captured_at": None,
        },
    )
    return evidence


def seed_evidence(owner: User, foreman: User) -> list[str]:
    # Una sola vez: si ya se adjuntó o eliminó alguna foto, no se agregan más.
    if HealthEvidenceAuditEvent.objects.filter(producer_ref=owner.producer_id).exists():
        return []
    monitoring = (
        PhytosanitaryMonitoring.objects.filter(
            activity__plot__farm__producer=owner.producer, activity__plot__farm__name=DEMO_FARM
        )
        .order_by("activity__done_date", "activity_id")
        .first()
    )
    if monitoring is None:
        return []
    _attach(foreman, monitoring.activity_id, *KEPT)
    delete_evidence(foreman, _attach(foreman, monitoring.activity_id, *DISCARDED).pk)
    return ["Evidencia: una foto en un monitoreo y otra eliminada"]
