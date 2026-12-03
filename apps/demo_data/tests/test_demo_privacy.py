import pytest

from apps.accounts.auth.privacy import has_accepted_current_policy
from apps.accounts.models import User
from apps.buyers.models import Buyer
from apps.common.privacy import PRIVACY_POLICY_VERSION
from apps.demo_data.seed import seed_demo_data
from apps.producers.models import Producer

pytestmark = pytest.mark.django_db

DEMO_EMAILS = [
    "administrador@example.com",
    "productor@example.com",
    "capataz@example.com",
    "operario@example.com",
    "calidad@example.com",
    "comercializador@example.com",
]


def test_the_demo_accounts_and_records_come_authorized():
    seed_demo_data()

    accounts = User.objects.filter(email__in=DEMO_EMAILS)
    assert len(accounts) == len(DEMO_EMAILS)
    assert all(has_accepted_current_policy(account) for account in accounts)
    for model in (Producer, Buyer):
        assert not model.objects.exclude(
            data_authorization_version=PRIVACY_POLICY_VERSION,
            data_authorization_by__isnull=False,
            data_authorization_at__isnull=False,
        ).exists()
