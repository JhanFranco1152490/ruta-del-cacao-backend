"""Qué IP se toma como la del cliente, de la que dependen el bloqueo de acceso y los límites."""

import pytest
from django.test import RequestFactory

from apps.common.client_ip import ClientIPThrottle, client_ip

PROXY = "10.0.0.1"
CLIENT = "203.0.113.7"
HEADER = "X-Client-IP"


def request_with(value=None, **extra):
    if value is not None:
        extra["HTTP_X_CLIENT_IP"] = value
    return RequestFactory().get("/", REMOTE_ADDR=PROXY, **extra)


@pytest.fixture
def declared_header(settings):
    settings.CLIENT_IP_HEADER = HEADER


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (CLIENT, CLIENT),
        (f" {CLIENT} ", CLIENT),
        (f"{CLIENT}:51234", CLIENT),
        ("2001:db8::7", "2001:db8::7"),
    ],
)
def test_the_declared_header_gives_the_client_address(declared_header, value, expected):
    assert client_ip(request_with(value)) == expected


@pytest.mark.parametrize("value", [None, "", "no-es-una-ip", f"198.51.100.1, {CLIENT}"])
def test_a_missing_or_unusable_header_falls_back_to_the_connection(declared_header, value):
    assert client_ip(request_with(value)) == PROXY


def test_the_header_is_ignored_unless_it_is_declared(settings):
    settings.CLIENT_IP_HEADER = ""

    assert client_ip(request_with(CLIENT)) == PROXY


def test_the_throttles_count_by_the_declared_header(declared_header):
    assert ClientIPThrottle.get_ident(None, request_with(CLIENT)) == CLIENT
