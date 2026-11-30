"""Las cifras, los meses y los tamaños que el servidor entrega ya escritos."""

from datetime import date
from decimal import Decimal

import pytest

from apps.common.formatting import format_file_size, format_number, month_and_year


@pytest.mark.parametrize(
    ("value", "text"),
    [
        ("25.000", "25"),
        ("2.500", "2,5"),
        ("0.001", "0,001"),
        ("100.000", "100"),
        (1800, "1.800"),
        (Decimal("1250.75"), "1.250,75"),
        ("0", "0"),
    ],
)
def test_a_number_is_written_without_the_zeros_it_does_not_need(value, text):
    assert format_number(value) == text


@pytest.mark.parametrize(
    ("value", "decimals", "text"),
    [("20", 1, "20,0"), (Decimal("1250.5"), 1, "1.250,5"), (18500, 0, "18.500")],
)
def test_a_measurement_keeps_its_decimals(value, decimals, text):
    assert format_number(value, decimals) == text


def test_a_month_is_written_with_its_name():
    assert month_and_year(date(2017, 4, 1)) == "abril de 2017"


@pytest.mark.parametrize(
    ("size", "text"),
    [(193, "193 B"), (1409, "1 KB"), (350_000, "342 KB"), (1_258_291, "1,2 MB")],
)
def test_a_file_size_is_written_in_the_unit_that_reads_best(size, text):
    assert format_file_size(size) == text
