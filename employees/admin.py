from django.contrib import admin
from .models import Department, Position, Employee

# Register your models here.
@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    #Admin interface for Departments
    list_display = ['name', 'code', 'manager', 'employee_count', 'is_active', 'created_at'] 
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'code', 'description']
    ordering = ['name']
    fieldsets = (
        ('Department Information', {
            'fields': ('name', 'code', 'description')
        }),
        ('Management', {
            'fields': ('manager', 'is_active')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    #Admin interface for Positions
    list_display = ['title', 'code', 'department', 'salary_range_min', 'salary_range_max', 'is_active', 'created_at'] 
    list_filter = ['department', 'is_active', 'created_at']
    search_fields = ['title', 'code', 'description']
    ordering = ['title']
    
    fieldsets = (
        ('Position Information', {
            'fields': ('title', 'code', 'department', 'description')
        }),
        ('Salary Range', {
            'fields': ('salary_range_min', 'salary_range_max')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )   
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    #Admin interface for Employees
    list_display = ['employee_id', 'get_full_name', 'department', 'position', 'employment_status', 'date_joined', 'is_active']
    list_filter = ['employment_status', 'department', 'position', 'gender', 'is_active', 'date_joined']
    search_fields = ['employee_id', 'first_name', 'last_name', 'email', 'phone_number'] 
    ordering = ['-created_at']   
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'employee_id',
                'first_name',
                'middle_name',
                'last_name',
                'date_of_birth',
                'gender',
                'marital_status'
            )
        }),
        ('Contact Information', {
            'fields': (
                'email',
                'phone_number',
                'alternate_phone',
                'address_line1',
                'address_line2',
                'city',
                'state',
                'postal_code',
                'country'
            )
        }),
        ('Employment Details', {
            'fields': (
                'department',
                'position',
                'employment_status',
                'date_joined',
                'date_left',
                'salary'
            )
        }),
        ('Emergency Contact', {
            'fields': (
                'emergency_contact_name',
                'emergency_contact_relationship',
                'emergency_contact_phone'
            )
        }),
        ('Documents', {
            'fields': (
                'profile_photo',
                'cv_document',
                'id_document'
            )
        }),
        ('Additional Information', {
            'fields': (
                'notes',
                'user',
                'is_active'
            )
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    date_hierarchy = 'date_joined'
    
    def save_model(self, request, obj, form, change):
       #Set created_by to current user if new
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)