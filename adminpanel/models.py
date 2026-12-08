from django.conf import settings
from django.db import models


class AdminActivityLog(models.Model):
    """Audit trail of all administrator actions across Global Hearts."""

    admin_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name='admin_activity_logs',
    )
    action = models.CharField(max_length=140)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        actor = self.admin_user.email if self.admin_user else 'System'
        return f'{actor}: {self.action} ({self.created_at:%Y-%m-%d %H:%M})'

    @classmethod
    def record(cls, request, action: str, target_type: str = '', target_id: str = '', details: str = ''):
        ip = None
        if request is not None:
            forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
            ip = forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')
        user = request.user if request is not None and request.user.is_authenticated else None
        return cls.objects.create(
            admin_user=user,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
            details=details,
            ip_address=ip,
        )
