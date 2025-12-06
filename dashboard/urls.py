from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('activities/', views.activity_log_view, name='activity_log'),
]