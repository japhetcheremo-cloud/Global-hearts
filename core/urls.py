from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('pricing/', views.pricing, name='pricing'),
    path('safety/', views.safety, name='safety'),
    path('terms/', views.terms, name='terms'),
    path('contact/', views.contact, name='contact'),
]
