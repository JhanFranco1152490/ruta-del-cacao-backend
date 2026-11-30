from django.apps import AppConfig


class PostharvestParametersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.postharvest_parameters"

    def ready(self):
        from apps.common.contracts.postharvest_parameters import (
            register_drying_parameters,
            register_fermentation_parameters,
        )
        from apps.common.contracts.producer_dependents import register_dependent

        from .producer_dependent import parameters_dependent
        from .services.read import current_fermentation_parameters, current_parameters

        # Cómo leen las demás apps los parámetros vigentes de un productor.
        register_drying_parameters(current_parameters)
        register_fermentation_parameters(current_fermentation_parameters)
        # Lo que esta app elimina cuando se elimina un productor creado por error.
        register_dependent(parameters_dependent)

        # Su historial, en la bitácora de cambios.
        from apps.common.contracts.audit_log import register_audit_source

        from .audit_log import SOURCE

        register_audit_source("postharvest_parameters", SOURCE)
