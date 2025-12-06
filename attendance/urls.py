from django.urls import path
from . import views

urlpatterns = [
    path('', views.attendance_list_view, name='attendance_list'),
    path('my/', views.my_attendance_view, name='my_attendance'),
    path('mark/', views.attendance_mark_view, name='attendance_mark'),
    path('bulk-mark/', views.attendance_bulk_mark_view, name='attendance_bulk_mark'),
    path('checkin/', views.attendance_checkin_view, name='attendance_checkin'),
    path('checkout/', views.attendance_checkout_view, name='attendance_checkout'),
    path('reports/monthly/', views.attendance_monthly_report_view, name='attendance_monthly_report'),
]
