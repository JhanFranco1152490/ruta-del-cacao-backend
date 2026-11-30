from rest_framework import serializers

from apps.common.contracts.audit_log import ACTION_GROUPS, AUDIT_RECORD_TYPES


class AuditOptionsQuerySerializer(serializers.Serializer):
    # Solo lo usa la cuenta técnica, y para ella es obligatorio; las demás ven lo suyo.
    producer = serializers.UUIDField(required=False)


class AuditLogQuerySerializer(AuditOptionsQuerySerializer):
    actor = serializers.UUIDField(required=False)
    record_type = serializers.ChoiceField(choices=AUDIT_RECORD_TYPES, required=False)
    record_id = serializers.UUIDField(required=False)
    action_group = serializers.ChoiceField(choices=ACTION_GROUPS, required=False)
    # Los códigos son de cada tipo de registro: si es de ese tipo lo dice el servicio.
    action = serializers.CharField(required=False, max_length=32)

    def get_fields(self):
        fields = super().get_fields()
        # `from` es palabra reservada de Python: no puede ser el nombre de un atributo. El periodo
        # es opcional: sin él, toda la bitácora.
        fields["from"] = serializers.DateField(required=False)
        fields["to"] = serializers.DateField(required=False)
        return fields

    def validate(self, attrs):
        if "from" in attrs and "to" in attrs and attrs["to"] < attrs["from"]:
            raise serializers.ValidationError({"to": ["Debe ser igual o posterior a `from`."]})
        if "record_type" not in attrs:
            # Un registro y una acción solo se identifican dentro de su tipo.
            missing = {
                name: ["Requiere `record_type`."]
                for name in ("action", "record_id")
                if name in attrs
            }
            if missing:
                raise serializers.ValidationError(missing)
        return attrs
