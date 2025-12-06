from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError

# Create your models here.
class LeaveType(models.Model):
 # Types of leave available in the organization
    name = models.CharField(max_length=100, unique=True, help_text="Leave type name (e.g., Annual Leave, Sick Leave)")
    code = models.CharField(max_length=10, unique=True, help_text="Short code for leave type")  
    description = models.TextField(blank=True, help_text="Description of leave type")
    default_days = models.IntegerField(validators=[MinValueValidator(0)], default=21, help_text="Default number of days per year")
    requires_approval = models.BooleanField(default=True, help_text="Whether this leave type requires approval")
    is_paid = models.BooleanField(default=True, help_text="Whether this leave is paid")
    color = models.CharField( max_length=7, default='#007bff', help_text="Color code for calendar display (hex format)")
    is_active = models.BooleanField(default=True, help_text="Whether this leave type is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Leave Type'
        verbose_name_plural = 'Leave Types'
    
    def __str__(self):
        return f"{self.name} ({self.code})"

class LeaveBalance(models.Model):
    #Track leave balance for each employee
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='leave_balances')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name='balances')
    year = models.IntegerField(help_text="Year for which balance is tracked")
    total_days = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(0)], help_text="Total leave days allocated")
    used_days = models.DecimalField(max_digits=5, decimal_places=1, default=0, validators=[MinValueValidator(0)], help_text="Leave days used")    
    pending_days = models.DecimalField(max_digits=5, decimal_places=1, default=0, validators=[MinValueValidator(0)], help_text="Leave days pending approval")    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-year', 'employee', 'leave_type']
        verbose_name = 'Leave Balance'
        verbose_name_plural = 'Leave Balances'
        unique_together = ['employee', 'leave_type', 'year']
    
    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.leave_type.name} ({self.year})"
    
    @property
    def remaining_days(self):
        #Calculate remaining leave days
        return float(self.total_days) - float(self.used_days) - float(self.pending_days)
    
    @property
    def available_days(self):
        #Calculate available days (excluding pending)
        return float(self.total_days) - float(self.used_days)

class LeaveRequest(models.Model):
    #Employee leave requests    
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        CANCELLED = 'CANCELLED', 'Cancelled'
    
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='leave_requests', help_text="Employee requesting leave")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name='requests', help_text="Type of leave being requested")    
    start_date = models.DateField(help_text="Leave start date")    
    end_date = models.DateField(help_text="Leave end date")
    days_requested = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(0.5)], help_text="Number of days requested")
    reason = models.TextField(help_text="Reason for leave request")    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, help_text="Current status of the request")    
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='leave_requests_reviewed', help_text="User who reviewed the request")    
    reviewed_at = models.DateTimeField(null=True, blank=True, help_text="When the request was reviewed") 
    review_comments = models.TextField(blank=True, help_text="Comments from reviewer")
    attachment = models.FileField(upload_to='leave_attachments/', null=True, blank=True, help_text="Supporting document (e.g., medical certificate)")    
    is_half_day = models.BooleanField(default=False, help_text="Whether this is a half-day leave")    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Leave Request'
        verbose_name_plural = 'Leave Requests'
        indexes = [
            models.Index(fields=['employee', 'status']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['start_date', 'end_date']),
        ]
    
    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.leave_type.name} ({self.start_date} to {self.end_date})"
    
    def clean(self):
       #Validate leave request        
        # Validate dates
        if self.end_date < self.start_date:
            raise ValidationError("End date must be after or equal to start date")
        
        # Check for overlapping leaves
        if self.employee_id:
            overlapping = LeaveRequest.objects.filter(
                employee=self.employee,
                status__in=[self.Status.PENDING, self.Status.APPROVED]
            ).filter(
                start_date__lte=self.end_date,
                end_date__gte=self.start_date
            )
            
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            
            if overlapping.exists():
                raise ValidationError("You already have a leave request for this period")
    
    def save(self, *args, **kwargs):
        # Calculate days if not set
        if not self.days_requested:
            self.days_requested = self.calculate_leave_days()
        
        super().save(*args, **kwargs)
    
    def calculate_leave_days(self):
        #Calculate number of leave days (excluding weekends)
        if self.is_half_day:
            return 0.5
        
        days = 0
        current_date = self.start_date
        
        while current_date <= self.end_date:
            # Count only weekdays (Monday=0, Sunday=6)
            if current_date.weekday() < 5:  # Monday to Friday
                days += 1
            current_date += timedelta(days=1)
        
        return days
    
    @property
    def is_pending(self):
        #Check if request is pending
        return self.status == self.Status.PENDING
    
    @property
    def is_approved(self):
       #Check if request is approved
        return self.status == self.Status.APPROVED
    
    @property
    def is_rejected(self):
        #Check if request is rejected
        return self.status == self.Status.REJECTED
    
    @property
    def can_be_cancelled(self):
        #Check if request can be cancelled
        return self.status in [self.Status.PENDING, self.Status.APPROVED] and self.start_date > timezone.now().date()

class LeaveHistory(models.Model):
    # Track history of leave request status changes
    leave_request = models.ForeignKey(LeaveRequest, on_delete=models.CASCADE, related_name='history')    
    action = models.CharField(max_length=50, help_text="Action taken (e.g., Submitted, Approved, Rejected)")    
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    comments = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Leave History'
        verbose_name_plural = 'Leave Histories'
    
    def __str__(self):
        return f"{self.leave_request} - {self.action} at {self.timestamp}"