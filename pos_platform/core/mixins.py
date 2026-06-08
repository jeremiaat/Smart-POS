from datetime import datetime
from core.models import AuditLog

class AuditLogMixin:
    """
    Mixin to automatically create audit log entries
    for create, update, and delete actions.
    """

    def log_action(self, instance, action):
        AuditLog.objects.create(
            user=self.request.user,
            action=action,
            entity=instance.__class__.__name__,
            entity_id=instance.id,
            timestamp=datetime.now()
        )

    def perform_create(self, serializer):
        instance = serializer.save()
        self.log_action(instance, f"Created {instance.__class__.__name__}")

    def perform_update(self, serializer):
        instance = serializer.save()
        self.log_action(instance, f"Updated {instance.__class__.__name__}")

    def perform_destroy(self, instance):
        entity_name = instance.__class__.__name__
        entity_id = instance.id
        instance.delete()
        AuditLog.objects.create(
            user=self.request.user,
            action=f"Deleted {entity_name}",
            entity=entity_name,
            entity_id=entity_id,
            timestamp=datetime.now()
        )
