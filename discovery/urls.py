from django.urls import path
from . import views

app_name = 'discovery'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('discover/', views.discover_view, name='discover'),
    path('members/<int:profile_id>/', views.member_detail_view, name='member_detail'),
]
