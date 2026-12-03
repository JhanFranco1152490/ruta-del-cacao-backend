import re

from django.conf import settings
from django.core import mail
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.privacy import PRIVACY_POLICY_VERSION

from .factories import DEFAULT_PASSWORD

LOGIN_URL = "/api/auth/login"
RESET_REQUEST_URL = "/api/auth/password-reset/request"
RESET_CONFIRM_URL = "/api/auth/password-reset/confirm"
ACTIVATION_CONFIRM_URL = "/api/auth/activation/confirm"


def csrf_client():
    """Cliente que se comporta como el navegador: exige CSRF y ya trae el token."""
    client = APIClient(enforce_csrf_checks=True)
    client.credentials(HTTP_X_CSRFTOKEN=client.get("/api/auth/csrf").data["csrf_token"])
    return client


def open_session(client, user):
    """Deja en el cliente las cookies JWT de una sesión real del usuario y lo devuelve."""
    refresh = RefreshToken.for_user(user)
    client.cookies[settings.AUTH_ACCESS_COOKIE] = str(refresh.access_token)
    client.cookies[settings.AUTH_REFRESH_COOKIE] = str(refresh)
    return client


def login_by_email(client, email, password=DEFAULT_PASSWORD, **extra):
    return client.post(
        LOGIN_URL,
        {"login_method": "email", "email": email, "password": password},
        format="json",
        **extra,
    )


def login_by_document(client, number, document_type="CC", password=DEFAULT_PASSWORD):
    return client.post(
        LOGIN_URL,
        {
            "login_method": "document",
            "document_type": document_type,
            "identity_document": number,
            "password": password,
        },
        format="json",
    )


def reset_link_params(message) -> tuple[str, str]:
    uid = re.search(r"uid=([^&\s]+)", message.body).group(1)
    token = re.search(r"token=([^&\s]+)", message.body).group(1)
    return uid, token


def request_reset_link(client, email) -> tuple[str, str]:
    client.post(RESET_REQUEST_URL, {"email": email}, format="json")
    return reset_link_params(mail.outbox[-1])


def confirm_reset(client, uid, token, password, confirmation=None):
    return client.post(
        RESET_CONFIRM_URL,
        {
            "uid": uid,
            "token": token,
            "new_password": password,
            "new_password_confirmation": confirmation or password,
        },
        format="json",
    )


def reset_password(client, email, new_password):
    uid, token = request_reset_link(client, email)
    return confirm_reset(client, uid, token, new_password)


def confirm_activation_request(
    client, uid, token, password, confirmation=None, policy_version=PRIVACY_POLICY_VERSION
):
    body = {
        "uid": uid,
        "token": token,
        "new_password": password,
        "new_password_confirmation": confirmation or password,
    }
    if policy_version is not None:
        body["accepted_policy_version"] = policy_version
    return client.post(ACTIVATION_CONFIRM_URL, body, format="json")
