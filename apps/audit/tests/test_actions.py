"""Las acciones que cada historial ofrece para filtrar y en qué grupo caen. Una acción nueva en un
historial hace fallar esta tabla: hay que decir si da de alta, cambia o quita."""

import pytest

from apps.common.contracts.audit_log import AUDIT_RECORD_TYPES, audit_source

# Por tipo de registro: las altas y lo que quita. Todo lo demás es un cambio.
EXPECTED = {
    "farm": (["created"], ["updated", "status_changed"], ["deleted"]),
    "plot": (["created"], ["updated", "status_changed"], ["deleted"]),
    "plot_characterization": (["created"], ["updated"], []),
    "input": (["created"], ["updated", "status_changed"], ["deleted"]),
    "activity": (["created"], ["updated", "completed"], ["deleted"]),
    "evidence": (["uploaded"], [], ["deleted"]),
    "harvest": (["created"], ["updated"], ["deleted"]),
    "lot": (["created", "qr_generated"], ["status_changed"], ["deleted"]),
    "postharvest_parameters": ([], ["updated", "reset"], []),
    "facility": (["created"], ["updated", "status_changed", "occupied", "released"], ["deleted"]),
    "fermentation": (
        ["started", "turn_created"],
        ["updated", "finished", "turn_updated"],
        ["turn_deleted"],
    ),
    "drying": (
        ["started", "log_created"],
        ["updated", "finished", "log_updated"],
        ["log_deleted"],
    ),
    "quality": (["evaluated", "classified"], ["evaluation_corrected", "discarded"], []),
    "stock": (["entered", "exited"], ["entry_corrected", "moved"], ["exit_voided"]),
    "warehouse": (["created"], ["updated", "status_changed"], ["deleted"]),
    "buyer": (["created"], ["updated", "status_changed"], ["deleted"]),
    "sale": (
        ["created", "invoice_attached"],
        ["invoice_replaced"],
        ["voided", "invoice_removed"],
    ),
    "account": (
        ["account_created"],
        [
            "account_updated",
            "account_activated",
            "account_deactivated",
            "account_reactivated",
            "account_roles_changed",
            "account_farm_changed",
        ],
        ["account_deleted"],
    ),
    "role": (["role_created"], ["role_updated"], ["role_deleted"]),
}


def test_every_record_type_is_in_the_table():
    assert set(EXPECTED) == set(AUDIT_RECORD_TYPES)


@pytest.mark.parametrize("record_type", AUDIT_RECORD_TYPES)
def test_each_source_offers_its_actions_by_group(record_type):
    actions = audit_source(record_type).actions

    grouped = tuple(
        sorted(action.value for action in actions if action.group == group)
        for group in ("added", "changed", "removed")
    )

    assert grouped == tuple(sorted(values) for values in EXPECTED[record_type])
    assert all(action.label for action in actions)
