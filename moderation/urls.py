from django.urls import path
from . import views

app_name = 'moderation'

urlpatterns = [
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/read-all/', views.mark_notifications_read_view, name='mark_read'),
    path('blocked/', views.blocked_members_view, name='blocked'),
    path('block/<int:user_id>/', views.block_member_view, name='block'),
    path('unblock/<int:user_id>/', views.unblock_member_view, name='unblock'),
    path('report/<int:user_id>/', views.report_member_view, name='report'),
    path('support/', views.member_support_view, name='support'),
]
