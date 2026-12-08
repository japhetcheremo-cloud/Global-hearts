from django.urls import path
from . import views

app_name = 'adminpanel'

urlpatterns = [
    path('', views.overview_view, name='overview'),
    path('members/', views.members_view, name='members'),
    path('members/<int:user_id>/verify/', views.toggle_verify_member_view, name='toggle_verify'),
    path('members/<int:user_id>/suspend/', views.toggle_suspend_member_view, name='toggle_suspend'),
    path('members/<int:user_id>/role/', views.update_member_role_view, name='update_role'),
    path('payments/', views.payments_view, name='payments'),
    path('payments/<int:payment_id>/approve/', views.approve_payment_view, name='approve_payment'),
    path('payments/<int:payment_id>/reject/', views.reject_payment_view, name='reject_payment'),
    path('memberships/', views.memberships_view, name='memberships'),
    path('memberships/<int:sub_id>/action/', views.subscription_action_view, name='subscription_action'),
    path('pricing/', views.pricing_settings_view, name='pricing'),
    path('reports/', views.reports_view, name='reports'),
    path('reports/<int:report_id>/resolve/', views.resolve_report_view, name='resolve_report'),
    path('support/', views.support_requests_view, name='support'),
    path('support/<int:ticket_id>/reply/', views.reply_ticket_view, name='reply_ticket'),
    path('cms/', views.cms_view, name='cms'),
    path('customer-care/', views.care_settings_view, name='care_settings'),
    path('logs/', views.logs_view, name='logs'),
]
