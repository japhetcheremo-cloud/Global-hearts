from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('membership/', views.membership_status_view, name='membership'),
    path('submit-payment/', views.submit_payment_view, name='submit_payment'),
    path('history/', views.payment_history_view, name='history'),
]
