"""Lo que el historial guarda de una cuenta: sus roles y las fincas en las que trabaja. Se guardan
los nombres y no los ids, porque un rol puede borrarse después y su nombre no es un dato
personal."""

from apps.common.audit import field_changes

from ..models import User


def role_names(user: User) -> list[str]:
    return sorted(user.groups.values_list("role__name", flat=True))


def _farm_names(user: User) -> list[str]:
    return sorted(user.farms.values_list("name", flat=True))


def scope_values(user: User) -> dict:
    return {"all_farms": user.all_farms, "farms": _farm_names(user)}


def _account_values(user: User) -> dict:
    """Con qué roles y alcance está una cuenta, solo lo que tiene: la cuenta Productor y la del
    Administrador no llevan fincas, y quien alcanza todas no tiene una lista."""
    values = {"roles": role_names(user)}
    if user.all_farms:
        values["all_farms"] = True
    elif farms := _farm_names(user):
        values["farms"] = farms
    return values


def created_changes(user: User) -> dict:
    values = _account_values(user)
    return field_changes({}, values, fields=values)


def deleted_changes(user: User) -> dict:
    """Se lee antes de eliminar la cuenta."""
    values = _account_values(user)
    return field_changes(values, {}, fields=values)
