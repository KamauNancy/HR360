from django.urls import path
from . import views

urlpatterns = [
    # Employee URLs
    path('', views.employee_list_view, name='employee_list'),
    path('create/', views.employee_create_view, name='employee_create'),
    path('<int:pk>/', views.employee_detail_view, name='employee_detail'),
    path('<int:pk>/update/', views.employee_update_view, name='employee_update'),
    path('<int:pk>/delete/', views.employee_delete_view, name='employee_delete'),
    
    # Department URLs
    path('departments/', views.department_list_view, name='department_list'),
    path('departments/create/', views.department_create_view, name='department_create'),
    path('departments/<int:pk>/update/', views.department_update_view, name='department_update'),
    
    # Position URLs
    path('positions/', views.position_list_view, name='position_list'),
    path('positions/create/', views.position_create_view, name='position_create'),
    path('positions/<int:pk>/update/', views.position_update_view, name='position_update'),
]