from django.contrib import admin
from .models import BlockedMember, Notification, Report, SupportTicket


@admin.register(BlockedMember)
class BlockedMemberAdmin(admin.ModelAdmin):
    list_display = ('blocker', 'blocked', 'created_at')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reporter', 'reported_user', 'category', 'status', 'created_at')
    list_filter = ('status', 'category')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'category', 'is_read', 'created_at')
    list_filter = ('category', 'is_read')


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'email', 'subject', 'status', 'created_at')
    list_filter = ('status',)
