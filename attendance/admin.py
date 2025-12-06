from django.contrib import admin
from .models import AttendanceRecord, AttendanceSettings, Holiday, AttendanceSummary

# Register your models here.
@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    #Admin interface for Attendance Records
    list_display = ['employee', 'date', 'status', 'check_in_time', 'check_out_time', 'working_hours', 'is_late', 'marked_by']
    list_filter = ['status', 'date', 'is_late', 'employee__department']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id', 'notes']    
    ordering = ['-date', 'employee']
    fieldsets = (
        ('Employee Information', {'fields': ('employee', 'date')}),
        ('Attendance Details', {'fields': ( 'status', 'check_in_time', 'check_out_time', 'working_hours')}),
        ('Late Tracking', {'fields': ('is_late', 'late_by_minutes')}),
        ('Additional Information', {'fields': ('overtime_hours', 'notes', 'marked_by')}),
    )
    readonly_fields = ['working_hours', 'created_at', 'updated_at']    
    date_hierarchy = 'date'
    
    def save_model(self, request, obj, form, change):
       #Set marked_by to current user if new"""
        if not change:
            obj.marked_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(AttendanceSettings)
class AttendanceSettingsAdmin(admin.ModelAdmin):
    #Admin interface for Attendance Settings
    list_display = ['organization_name', 'standard_work_start_time', 'standard_work_end_time', 'standard_work_hours_per_day', 'late_threshold_minutes']
    fieldsets = (
        ('Organization', {'fields': ('organization_name',)}),
        ('Work Hours', {'fields': ('standard_work_start_time', 'standard_work_end_time', 'standard_work_hours_per_day', 'half_day_hours')}),
        ('Late Policy', {'fields': ('late_threshold_minutes',)}),
        ('Weekend Settings', {'fields': ('weekend_days', 'auto_mark_weekends')}),
        ('Automation', {'fields': ('auto_mark_leaves', 'require_check_out')}),
    )
    
    def has_add_permission(self, request):
       #Only allow one settings instance
        return not AttendanceSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
       #Prevent deletion of settings
        return False

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    # Admin interface for Holidays
    list_display = ['name', 'date', 'is_mandatory', 'created_at']    
    list_filter = ['is_mandatory', 'date']
    search_fields = ['name', 'description']
    ordering = ['-date']    
    date_hierarchy = 'date'

@admin.register(AttendanceSummary)
class AttendanceSummaryAdmin(admin.ModelAdmin):
    #Admin interface for Attendance Summaries
    list_display = ['employee', 'month', 'year', 'days_present', 'days_absent', 'days_late', 'attendance_percentage']    
    list_filter = ['year', 'month', 'employee__department']
    search_fields = ['employee__first_name', 'employee__last_name']
    ordering = ['-year', '-month', 'employee']    
    readonly_fields = ['created_at', 'updated_at']    
    fieldsets = (
        ('Period', {'fields': ('employee', 'month', 'year')}),
        ('Statistics', {'fields': ('total_working_days', 'days_present', 'days_absent', 'days_late', 'days_on_leave', 'days_half_day')}),
        ('Hours', {'fields': ('total_working_hours', 'total_overtime_hours')}),
        ('Performance', {'fields': ('attendance_percentage',)}),
    )