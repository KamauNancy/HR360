from django.contrib import admin
from .models import ActivityLog, Announcement

# Register your models here.
@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    #Admin interface for Activity Logs
    list_display = ['user', 'activity_type', 'short_description', 'ip_address', 'timestamp']
    list_filter = ['activity_type', 'timestamp',]
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'description', 'ip_address']
    readonly_fields = ['user', 'activity_type', 'description', 'ip_address', 'timestamp'] 
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    def short_description(self, obj):
        #Display truncated description
        if len(obj.description) > 50:
            return f"{obj.description[:50]}..."
        return obj.description
    short_description.short_description = 'Description'
    
    def has_add_permission(self, request):
        #Disable manual creation of logs
        return False
    
    def has_change_permission(self, request, obj=None):
        #Disable editing of logs
        return False

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    #Admin interface for Announcements
    list_display = ['title', 'priority', 'is_active', 'created_by', 'created_at', 'expires_at', 'status']
    list_filter = ['priority', 'is_active', 'created_at',] 
    search_fields = ['title', 'message', 'created_by__username']
    readonly_fields = ['created_at', 'created_by']
    fieldsets = (
        ('Announcement Details', {
            'fields': ('title', 'message', 'priority')
        }),
        ('Status & Timing', {
            'fields': ('is_active', 'expires_at')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'created_at'
    
    ordering = ['-created_at']
    
    def status(self, obj):
        #Display current status of announcement
        if not obj.is_active:
            return '🔴 Inactive'
        elif obj.is_expired:
            return '⏰ Expired'
        else:
            return '🟢 Active'
    status.short_description = 'Status'
    
    def save_model(self, request, obj, form, change):
        """Set created_by to current user if new"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)