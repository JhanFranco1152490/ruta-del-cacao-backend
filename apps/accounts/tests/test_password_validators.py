import pytest
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.accounts.models import User


def build_user():
    return User(
        email="empleado.prueba@example.com",
        first_name="Luis Ernesto",
        last_name="Operario Prueba",
        document_type="CC",
        identity_document="1098765432",
    )


def test_a_password_like_the_email_is_rejected_without_naming_the_internal_field():
    with pytest.raises(ValidationError) as error:
        validate_password("empleado.prueba@example.com", user=build_user())

    assert error.value.messages == [
        "La contraseña se parece demasiado a tus datos personales "
        "(correo, nombres, apellidos o documento)."
    ]


def test_a_password_like_the_document_is_rejected():
    with pytest.raises(ValidationError) as error:
        validate_password("1098765432", user=build_user())

    assert "datos personales" in error.value.messages[0]


def test_an_unrelated_password_is_accepted():
    validate_password("Cacao-Verde-2026-x", user=build_user())
