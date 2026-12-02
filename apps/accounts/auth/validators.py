from django.contrib.auth.password_validation import UserAttributeSimilarityValidator
from django.core.exceptions import ValidationError


class PersonalDataSimilarityValidator(UserAttributeSimilarityValidator):
    # El mensaje de Django nombra el campo como se llama en el modelo («muy parecida a email»):
    # se dice en español y sin el nombre interno.
    def get_error_message(self):
        return (
            "La contraseña se parece demasiado a tus datos personales "
            "(correo, nombres, apellidos o documento)."
        )


class MaximumLengthValidator:
    def validate(self, password, user=None):
        if len(password) > 50:
            raise ValidationError(self.get_help_text(), code="password_too_long")

    def get_help_text(self):
        return "La contraseña debe tener como máximo 50 caracteres."
