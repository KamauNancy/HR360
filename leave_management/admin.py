from django.contrib import admin

from .models import LeaveType, LeaveBalance, LeaveRequest, LeaveHistory

# Register your models here.
@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    #Admin interface for Leave Types
    list_display = ['name', 'code', 'default_days', 'is_paid', 'requires_approval', 'is_active']    
    list_filter = ['is_paid', 'requires_approval', 'is_active']
    search_fields = ['name', 'code']
    ordering = ['name']
    fieldsets = (
        ('Basic Information', {'fields': ('name', 'code', 'description', 'color')}),
        ('Leave Settings', {'fields': ('default_days', 'is_paid', 'requires_approval')}),
        ('Status', {'fields': ('is_active',)}),
    )

@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    #Admin interface for Leave Balances
    list_display = ['employee', 'leave_type', 'year', 'total_days', 'used_days', 'pending_days', 'remaining_days']    
    list_filter = ['year', 'leave_type']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    ordering = ['-year', 'employee']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    #Admin interface for Leave Requests
    list_display = ['employee', 'leave_type', 'start_date', 'end_date', 'days_requested', 'status', 'created_at']
    list_filter = ['status', 'leave_type', 'start_date', 'created_at']    
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id', 'reason']    
    ordering = ['-created_at']
    fieldsets = (
        ('Employee Information', {'fields': ('employee', 'leave_type')}),
        ('Leave Details', {'fields': ('start_date', 'end_date', 'days_requested', 'is_half_day', 'reason', 'attachment')}),
        ('Status', {'fields': ('status', 'reviewed_by', 'reviewed_at', 'review_comments')}),
    )
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'start_date'

@admin.register(LeaveHistory)
class LeaveHistoryAdmin(admin.ModelAdmin):
    #Admin interface for Leave History
    list_display = ['leave_request', 'action', 'performed_by', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['leave_request__employee__first_name', 'comments']
    ordering = ['-timestamp']
    readonly_fields = ['timestamp']
    
    def has_add_permission(self, request):
        #Disable manual creation
        return False
    
    def has_change_permission(self, request, obj=None):
        #Disable editing
        return False