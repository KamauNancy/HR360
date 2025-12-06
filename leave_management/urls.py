from django.urls import path
from . import views

urlpatterns = [
    # Leave Request URLs
    path('', views.leave_list_view, name='leave_list'),
    path('create/', views.leave_create_view, name='leave_create'),
    path('<int:pk>/', views.leave_detail_view, name='leave_detail'),
    path('<int:pk>/update/', views.leave_update_view, name='leave_update'),
    path('<int:pk>/cancel/', views.leave_cancel_view, name='leave_cancel'),
    path('<int:pk>/review/', views.leave_review_view, name='leave_review'),
    
    # Leave Balance
    path('balance/', views.leave_balance_view, name='leave_balance'),
]