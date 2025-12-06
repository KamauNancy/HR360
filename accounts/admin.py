from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):

    # What fields appear in the list page
    list_display = ['username', 'email', 'get_full_name', 'role', 'employee_id', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'employee_id']
    ordering = ['-date_joined']

    # Which fields are READ ONLY
    readonly_fields = ['date_joined', 'last_login']

    # Layout when viewing/editing an existing user
    fieldsets = (
        ('Login Information', {'fields': ('username', 'password')}),
        ('Personal Information', {'fields': ('first_name', 'last_name', 'email', 'phone_number', 'profile_picture')}),
        ('Role & Permissions', {'fields': ('role', 'employee_id', 'is_active', 'is_staff', 'is_superuser','groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login', 'date_joined')}),   # OK because read-only
    )

    # Layout when adding a new user
    add_fieldsets = (
        ('Login Credentials', {'classes': ('wide',),'fields': ('username', 'password1', 'password2'),}),
        ('Personal Information', {'classes': ('wide',), 'fields': ('first_name', 'last_name', 'email', 'phone_number'),}),
        ('Role Assignment', {'classes': ('wide',), 'fields': ('role', 'employee_id', 'is_active'),}),
    )

    # Custom full name display
    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'
