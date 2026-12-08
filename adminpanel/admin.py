from django.contrib import admin
from .models import AdminActivityLog


@admin.register(AdminActivityLog)
class AdminActivityLogAdmin(admin.ModelAdmin):
    list_display = ('admin_user', 'action', 'target_type', 'target_id', 'created_at')
    list_filter = ('target_type',)
    readonly_fields = ('admin_user', 'action', 'target_type', 'target_id', 'details', 'ip_address', 'created_at')
