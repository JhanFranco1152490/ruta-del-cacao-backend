from apps.common.privacy import PRIVACY_POLICY_VERSION

from ..exceptions import PolicyVersionOutdated
from ..models import PolicyAcceptance


def accept_policy(user, version: str, source: PolicyAcceptance.Source) -> None:
    """Deja constancia de la aceptación. Solo vale la versión vigente: quien envía otra leyó un
    texto distinto. Repetirla conserva la primera constancia."""
    if version != PRIVACY_POLICY_VERSION:
        raise PolicyVersionOutdated()
    PolicyAcceptance.objects.get_or_create(user=user, version=version, defaults={"source": source})


def has_accepted_current_policy(user) -> bool:
    return PolicyAcceptance.objects.filter(user=user, version=PRIVACY_POLICY_VERSION).exists()
