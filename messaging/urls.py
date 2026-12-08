from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.inbox_view, name='inbox'),
    path('start/<int:user_id>/', views.start_conversation_view, name='start'),
    path('<int:conversation_id>/', views.chat_detail_view, name='chat_detail'),
]
