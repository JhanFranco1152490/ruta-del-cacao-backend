from rest_framework import serializers

from apps.common.contracts.audit_log import (
    ACTION_GROUPS,
    AUDIT_RECORD_TYPES,
    HIDDEN_REASONS,
    KINDS,
    RECORD_TYPE_LABELS,
)


class AuditChangeSerializer(serializers.Serializer):
    field = serializers.CharField()
    label = serializers.CharField()
    kind = serializers.ChoiceField(choices=KINDS)
    # Texto, número, fecha o verdadero/falso según `kind`; nulo si `hidden` dice por qué.
    before = serializers.JSONField(allow_null=True)
    after = serializers.JSONField(allow_null=True)
    hidden = serializers.ChoiceField(choices=HIDDEN_REASONS, allow_null=True)


class AuditActorSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    full_name = serializers.CharField()


class AuditRecordSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="record_id", allow_null=True)
    label = serializers.CharField(source="record_label")
    deleted = serializers.BooleanField(source="record_deleted")


class AuditEntrySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    occurred_at = serializers.DateTimeField()
    actor = serializers.SerializerMethodField()
    # Sin autor y `true`: lo hizo el sistema. Sin autor y `false`: su cuenta se eliminó.
    by_system = serializers.BooleanField()
    record_type = serializers.ChoiceField(choices=AUDIT_RECORD_TYPES)
    record_type_label = serializers.SerializerMethodField()
    record = AuditRecordSerializer(source="*")
    action = serializers.CharField()
    action_label = serializers.CharField()
    changes = AuditChangeSerializer(many=True)

    def get_actor(self, entry) -> AuditActorSerializer(allow_null=True):
        # Sin la cuenta (se eliminó o no la hubo), sin autor.
        if entry.actor_id is None or entry.actor_name is None:
            return None
        return AuditActorSerializer({"id": entry.actor_id, "full_name": entry.actor_name}).data

    def get_record_type_label(self, entry) -> str:
        return RECORD_TYPE_LABELS[entry.record_type]


class AuditOptionActorSerializer(AuditActorSerializer):
    is_active = serializers.BooleanField()


class AuditActionOptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


class AuditActionGroupOptionSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=ACTION_GROUPS)
    label = serializers.CharField()


class AuditRecordTypeOptionSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=AUDIT_RECORD_TYPES)
    label = serializers.CharField()
    actions = AuditActionOptionSerializer(many=True)


class AuditOptionsSerializer(serializers.Serializer):
    actors = AuditOptionActorSerializer(many=True)
    record_types = AuditRecordTypeOptionSerializer(many=True)
    action_groups = AuditActionGroupOptionSerializer(many=True)
