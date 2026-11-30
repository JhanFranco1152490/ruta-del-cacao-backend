"""Cómo se escribe en Colombia lo que el servidor entrega ya como texto: las cifras con punto de
miles y coma decimal, el nombre de los meses y el tamaño de un archivo."""

from datetime import date
from decimal import Decimal

MONTHS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
KILOBYTE = 1024
MEGABYTE = KILOBYTE * KILOBYTE


def with_thousands(text: str) -> str:
    """Del formato de Python (1,250.5) al colombiano (1.250,5)."""
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def format_number(value, decimals: int | None = None) -> str:
    """Una cifra escrita. Con `decimals`, siempre con esos (una medición); sin él, solo los que
    tiene: «25.000» es «25», que con los ceros se leería como veinticinco mil."""
    number = Decimal(str(value))
    if decimals is None:
        decimals = max(0, -number.normalize().as_tuple().exponent)
    return with_thousands(f"{number:,.{decimals}f}")


def month_and_year(day: date) -> str:
    return f"{MONTHS[day.month - 1]} de {day.year}"


def format_file_size(size: int) -> str:
    if size < KILOBYTE:
        return f"{size} B"
    if size < MEGABYTE:
        return f"{round(size / KILOBYTE)} KB"
    return f"{format_number(Decimal(size) / MEGABYTE, 1)} MB"
