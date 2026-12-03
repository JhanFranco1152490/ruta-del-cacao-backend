from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.common.choices import DocumentType
from apps.common.ownership import reaches_all_farms
from apps.common.privacy import PRIVACY_POLICY_VERSION
from apps.common.validators import strip_document_separators, validate_document_digits

from ..access import roles_of
from ..models import User
from ..users.activation import user_from_activation_link
from ..users.serializers import AccountFarmSerializer, AccountRoleSerializer
from .privacy import has_accepted_current_policy
from .services import user_from_reset_link


class LoginSerializer(serializers.Serializer):
    login_method = serializers.ChoiceField(choices=["email", "document"])
    email = serializers.EmailField(required=False)
    document_type = serializers.ChoiceField(choices=DocumentType.choices, required=False)
    identity_document = serializers.CharField(max_length=50, required=False, trim_whitespace=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate(self, attrs):
        if attrs["login_method"] == "email":
            if (
                not attrs.get("email")
                or attrs.get("document_type")
                or attrs.get("identity_document")
            ):
                raise serializers.ValidationError("El modo correo requiere únicamente email.")
        elif (
            not attrs.get("document_type")
            or not attrs.get("identity_document")
            or attrs.get("email")
        ):
            raise serializers.ValidationError("El modo documento requiere tipo y número.")
        if attrs.get("identity_document"):
            attrs["identity_document"] = strip_document_separators(attrs["identity_document"])
            try:
                validate_document_digits(attrs["identity_document"])
            except DjangoValidationError as error:
                raise serializers.ValidationError({"identity_document": error.messages}) from error
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class NewPasswordSerializer(serializers.Serializer):
    # Un comentario y no un docstring: drf-spectacular lo tomaría como la descripción del
    # componente generado y publicaría este texto interno en los tipos del cliente. Campos y
    # validación de la contraseña nueva, compartidos por recuperación y activación.

    new_password = serializers.CharField(
        min_length=8, max_length=50, trim_whitespace=False, write_only=True
    )
    new_password_confirmation = serializers.CharField(
        min_length=8, max_length=50, trim_whitespace=False, write_only=True
    )

    def validate_new_password_against(self, user, attrs):
        if attrs["new_password"] != attrs["new_password_confirmation"]:
            raise serializers.ValidationError(
                {"new_password_confirmation": "Las contraseñas no coinciden."}
            )
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"new_password": list(error.messages)}) from error


class PasswordResetConfirmSerializer(NewPasswordSerializer):
    uid = serializers.CharField(max_length=64, write_only=True)
    token = serializers.CharField(max_length=128, write_only=True)

    def validate(self, attrs):
        user = user_from_reset_link(attrs["uid"], attrs["token"])
        self.validate_new_password_against(user, attrs)
        attrs["user"] = user
        return attrs


class ActivationConfirmSerializer(NewPasswordSerializer):
    uid = serializers.CharField(max_length=64, write_only=True)
    token = serializers.CharField(max_length=128, write_only=True)
    accepted_policy_version = serializers.CharField(max_length=16, write_only=True)

    def validate(self, attrs):
        user = user_from_activation_link(attrs["uid"], attrs["token"])
        self.validate_new_password_against(user, attrs)
        attrs["user"] = user
        return attrs


class PolicyAcceptanceSerializer(serializers.Serializer):
    version = serializers.CharField(max_length=16, write_only=True)


class SessionUserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    # Solo para que la interfaz sepa si ofrecer el selector de productor: el servidor decide
    # por su cuenta qué puede hacer cada petición, y esta respuesta nunca se lee como entrada.
    is_superuser = serializers.BooleanField(read_only=True)
    # Las fincas a las que está limitado un empleado, y si la cuenta alcanza todas las de su
    # productor (el Productor y la cuenta técnica). Con las dos la interfaz fija o no sus
    # selectores de finca; el servidor aplica el alcance por su cuenta en cada petición.
    farms = AccountFarmSerializer(many=True, read_only=True)
    all_farms = serializers.SerializerMethodField()
    # Si falta aceptar la política de datos vigente, y cuál es: la interfaz la pide antes de
    # seguir, y el servidor no bloquea las demás peticiones.
    policy_accepted = serializers.SerializerMethodField()
    policy_version = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "roles",
            "permissions",
            "producer_id",
            "is_superuser",
            "farms",
            "all_farms",
            "policy_accepted",
            "policy_version",
        ]

    def get_policy_accepted(self, user) -> bool:
        return has_accepted_current_policy(user)

    def get_policy_version(self, user) -> str:
        return PRIVACY_POLICY_VERSION

    def get_all_farms(self, user) -> bool:
        return user.is_superuser or (user.producer_id is not None and reaches_all_farms(user))

    @extend_schema_field(AccountRoleSerializer(many=True))
    def get_roles(self, user) -> list[dict]:
        return AccountRoleSerializer(roles_of(user), many=True).data

    def get_permissions(self, user) -> list[str]:
        return sorted(user.get_all_permissions())


class SessionSerializer(serializers.Serializer):
    user = SessionUserSerializer()


class ProfileProducerSerializer(serializers.Serializer):
    # El productor al que pertenece la cuenta, con su nombre para mostrarlo en "Mi cuenta". No es
    # un `ModelSerializer` de `Producer`: esta app no importa el modelo de otra.

    id = serializers.UUIDField()
    member_code = serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()


class ProfileSerializer(serializers.ModelSerializer):
    # Los datos de la propia cuenta. El documento y el teléfono van aquí y no en la sesión: la
    # sesión se pide en cada carga y el dispositivo guarda una copia de ella.

    producer = ProfileProducerSerializer(read_only=True, allow_null=True)
    farms = AccountFarmSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "document_type",
            "identity_document",
            "phone",
            "producer",
            "farms",
        ]
        read_only_fields = fields


class CsrfTokenSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()
