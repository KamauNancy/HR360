from django.db import models
from django.conf import settings
# Create your models here.
class ActivityLog(models.Model):
#Log system activities for audit trail and dashboard display
    class ActivityType(models.TextChoices):
        USER_LOGIN = 'LOGIN', 'User Login'
        USER_LOGOUT = 'LOGOUT', 'User Logout'
        EMPLOYEE_CREATED = 'EMP_CREATE', 'Employee Created'
        EMPLOYEE_UPDATED = 'EMP_UPDATE', 'Employee Updated'
        EMPLOYEE_DELETED = 'EMP_DELETE', 'Employee Deleted'
        LEAVE_REQUEST = 'LEAVE_REQ', 'Leave Request Submitted'
        LEAVE_APPROVED = 'LEAVE_APP', 'Leave Request Approved'
        LEAVE_REJECTED = 'LEAVE_REJ', 'Leave Request Rejected'
        ATTENDANCE_MARKED = 'ATT_MARK', 'Attendance Marked'
        USER_CREATED = 'USER_CREATE', 'User Account Created'
        USER_UPDATED = 'USER_UPDATE', 'User Account Updated'
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='activities', help_text="User who performed the action") 
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices, help_text="Type of activity")
    description = models.TextField(help_text="Detailed description of the activity")
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="IP address from which action was performed")
    timestamp = models.DateTimeField(auto_now_add=True, help_text="When the activity occurred")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'
        indexes = [models.Index(fields=['-timestamp']), models.Index(fields=['user', '-timestamp']),]
    
    def __str__(self):
        user_name = self.user.get_full_name() if self.user else "System"
        return f"{user_name} - {self.get_activity_type_display()} at {self.timestamp}"
    
    @classmethod
    def log_activity(cls, user, activity_type, description, ip_address=None):
        #Helper method to create activity logs
        return cls.objects.create(user=user, activity_type=activity_type, description=description, ip_address=ip_address)

class Announcement(models.Model):
    #System-wide announcements visible on dashboard
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    title = models.CharField(max_length=200, help_text="Announcement title")
    message = models.TextField(help_text="Announcement message content")
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM, help_text="Priority level of announcement")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='announcements', help_text="User who created the announcement")
    is_active = models.BooleanField(default=True, help_text="Whether announcement is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, help_text="When announcement should expire")
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Announcement'
        verbose_name_plural = 'Announcements'
    
    def __str__(self):
        return f"{self.title} ({self.get_priority_display()})"
    
    @property
    def is_expired(self):
        #Check if announcement has expired
        if not self.expires_at:
            return False
        from django.utils import timezone
        return timezone.now() > self.expires_at