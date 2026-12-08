from django.contrib import admin
from .models import WebsiteSettings


@admin.register(WebsiteSettings)
class WebsiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('site_name', 'whatsapp_enabled', 'telegram_enabled', 'updated_at')
