from rest_framework import status

from apps.common.exceptions import ApiError


class InvalidResetToken(ApiError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "El enlace no es válido o ya venció. Solicita uno nuevo."
    default_code = "invalid_reset_token"


class SessionExpired(ApiError):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "La sesión venció. Inicia sesión de nuevo."
    default_code = "authentication_failed"


class InvalidCredentials(ApiError):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Usuario o contraseña incorrectos."
    default_code = "invalid_credentials"


class AccountInactive(ApiError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "La cuenta está inactiva."
    default_code = "account_inactive"


class AccountLocked(ApiError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "La cuenta está bloqueada temporalmente. Intenta de nuevo en 15 minutos."
    default_code = "account_locked"


class PolicyVersionOutdated(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "La política de datos cambió. Recarga la página y revísala de nuevo."
    default_code = "policy_version_outdated"


class ExceedsOwnPermissions(ApiError):
    """Conceder, asignar o administrar más de lo que se tiene (nadie da lo que no tiene).

    `field` marca `permission_codes` o `role_ids` cuando el rechazo viene del cuerpo de la
    petición (conceder o asignar); al administrar una cuenta o un rol ya existente, el objeto
    lo identifica la URL y no hay campo que marcar.
    """

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "No puedes conceder, asignar ni administrar más de lo que tienes."
    default_code = "exceeds_own_permissions"

    def __init__(self, field=None):
        super().__init__(fields={field: [self.default_detail]} if field else {})


class SelfModification(ApiError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "No puedes modificar tu propia cuenta desde aquí."
    default_code = "self_modification"


class RoleImmutable(ApiError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Este rol es del sistema: no se puede editar ni borrar."
    default_code = "role_immutable"


class SelfRoleLockout(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "Este cambio te dejaría sin poder gestionar roles. "
        "Pide que otra persona con ese permiso lo haga."
    )
    default_code = "self_role_lockout"


class LastAdministrator(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Debe quedar al menos un administrador activo."
    default_code = "last_administrator"


class RoleNotFound(ApiError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "El rol no existe."
    default_code = "not_found"


class DuplicateRoleName(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Ya existe un rol con ese nombre."
    default_code = "duplicate_role_name"

    def __init__(self):
        super().__init__(fields={"name": [self.default_detail]})


class RoleInUse(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "El rol tiene cuentas asignadas: no se puede borrar."
    default_code = "role_in_use"


class AccountNotFound(ApiError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "La cuenta no existe."
    default_code = "not_found"


class DuplicateEmail(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "El correo ya está registrado."
    default_code = "duplicate_email"

    def __init__(self):
        super().__init__(fields={"email": [self.default_detail]})


class DuplicateAccountDocument(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "El documento ya está registrado en otra cuenta."
    default_code = "duplicate_document"

    def __init__(self):
        super().__init__(fields={"identity_document": [self.default_detail]})


class ProducerInactive(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "El productor está inactivo."
    default_code = "producer_inactive"


class ProducerAlreadyLinked(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "El productor ya tiene una cuenta vinculada."
    default_code = "producer_already_linked"


class AccountHasActivity(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "La cuenta ya inició sesión: desactívala en lugar de eliminarla."
    default_code = "account_has_activity"


class AccountHasPendingWork(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "La cuenta tiene labores por hacer en las fincas que deja."
    default_code = "account_has_pending_work"

    def __init__(self, pending: int, overdue: int):
        labors = "actividad" if pending == 1 else "actividades"
        message = (
            f"Tiene {pending} {labors} por hacer en las fincas que deja: reasígnalas o "
            "regístralas como realizadas antes de quitarle esas fincas."
        )
        if overdue:
            message += f" Las vencidas ({overdue}) se quedan a su nombre."
        # Cuántas, para que la pantalla lo diga; nunca cuáles.
        super().__init__(
            message, fields={"farm_ids": [message]}, extra={"pending": pending, "overdue": overdue}
        )


class NotActivationPending(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "La cuenta ya está activada."
    default_code = "not_activation_pending"


class AdministratorAlreadyExists(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Ya existe una cuenta Administrador."
    default_code = "administrator_already_exists"


class RoleScopeConflict(ApiError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = (
        "Estos roles piden alcances incompatibles: uno exige todas las fincas y otro una sola."
    )
    default_code = "role_scope_conflict"

    def __init__(self):
        super().__init__(fields={"role_ids": [self.default_detail]})


class RoleInUseOutsideScope(ApiError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = (
        "Este rol lo tienen cuentas de fincas que no alcanzas: pide a quien alcance todas las "
        "fincas que lo cambie."
    )
    default_code = "role_in_use_outside_scope"


class RoleScopeInUse(ApiError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Hay cuentas con este rol que no cumplirían el alcance nuevo."
    default_code = "role_scope_in_use"

    def __init__(self, accounts: int):
        noun = "cuenta" if accounts == 1 else "cuentas"
        message = (
            f"{accounts} {noun} con este rol no cumpliría el alcance nuevo: ajusta sus fincas "
            "antes de cambiarlo."
        )
        super().__init__(message, fields={"farm_scope": [message]}, extra={"accounts": accounts})
