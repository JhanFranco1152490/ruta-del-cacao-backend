"""La constancia de que el titular de unos datos autorizó su tratamiento, para los registros de
personas que no tienen que entrar a la aplicación: quien registra declara que la obtuvo."""

from django.db import models
from django.utils import timezone

from .privacy import PRIVACY_POLICY_VERSION


class DataAuthorizationRecord(models.Model):
    # Vacíos en los registros anteriores a que se pidiera la autorización: no se les inventa una.
    # Con valor por defecto en la base y no solo en el modelo: durante un despliegue puede haber
    # una versión anterior del código insertando filas sin conocer la columna.
    data_authorization_version = models.CharField(
        max_length=16, blank=True, db_default="", editable=False
    )
    data_authorization_at = models.DateTimeField(null=True, blank=True, editable=False)
    data_authorization_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="+",
    )

    class Meta:
        abstract = True

    def record_data_authorization(self, actor) -> None:
        """Anota la autorización contra la política vigente. No guarda el registro."""
        self.data_authorization_version = PRIVACY_POLICY_VERSION
        self.data_authorization_at = timezone.now()
        self.data_authorization_by = actor if actor.pk else None
