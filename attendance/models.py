from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import time, timedelta

# Create your models here.
class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        LATE = 'LATE', 'Late'
        HALF_DAY = 'HALF_DAY', 'Half Day'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'
        WEEKEND = 'WEEKEND', 'Weekend'
        HOLIDAY = 'HOLIDAY', 'Holiday'
    
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='attendance_records', help_text="Employee for this attendance record")    
    date = models.DateField(help_text="Date of attendance")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT, help_text="Attendance status")
    check_in_time = models.TimeField(null=True, blank=True, help_text="Time employee checked in")
    check_out_time = models.TimeField(null=True, blank=True, help_text="Time employee checked out")
    working_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Total working hours for the day")
    is_late = models.BooleanField(default=False, help_text="Whether employee arrived late")
    late_by_minutes = models.IntegerField(default=0, help_text="Minutes late (if applicable)")
    overtime_hours = models.DecimalField(max_digits=4, decimal_places=2, default=0, help_text="Overtime hours worked")
    notes = models.TextField(blank=True, help_text="Additional notes or remarks")    
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='attendance_marked', help_text="User who marked the attendance") 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', 'employee']
        verbose_name = 'Attendance Record'
        verbose_name_plural = 'Attendance Records'
        unique_together = ['employee', 'date']
        indexes = [
            models.Index(fields=['date', 'employee']),
            models.Index(fields=['employee', '-date']),
            models.Index(fields=['status', 'date']),
        ]
    
    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.date} ({self.get_status_display()})"
    
    def clean(self):
        """Validate attendance record"""
        # Check if date is in future
        if self.date > timezone.now().date():
            raise ValidationError("Cannot mark attendance for future dates")
        
        # Validate check-out time
        if self.check_in_time and self.check_out_time:
            if self.check_out_time <= self.check_in_time:
                raise ValidationError("Check-out time must be after check-in time")
    
    def save(self, *args, **kwargs):
        # Calculate working hours if both check-in and check-out exist
        if self.check_in_time and self.check_out_time:
            self.working_hours = self.calculate_working_hours()
            
            # Check if late
            settings_obj = AttendanceSettings.get_settings()
            if self.check_in_time > settings_obj.standard_work_start_time:
                self.is_late = True
                # Calculate late minutes
                start_datetime = timezone.now().replace(
                    hour=settings_obj.standard_work_start_time.hour,
                    minute=settings_obj.standard_work_start_time.minute,
                    second=0
                )
                checkin_datetime = timezone.now().replace(
                    hour=self.check_in_time.hour,
                    minute=self.check_in_time.minute,
                    second=0
                )
                delta = checkin_datetime - start_datetime
                self.late_by_minutes = int(delta.total_seconds() / 60)
            
            # Calculate overtime
            if self.working_hours:
                standard_hours = float(settings_obj.standard_work_hours_per_day)
                if float(self.working_hours) > standard_hours:
                    self.overtime_hours = float(self.working_hours) - standard_hours
        
        super().save(*args, **kwargs)
    
    def calculate_working_hours(self):
        """Calculate total working hours"""
        if not self.check_in_time or not self.check_out_time:
            return None
        
        # Convert times to datetime for calculation
        check_in = timezone.now().replace(
            hour=self.check_in_time.hour,
            minute=self.check_in_time.minute,
            second=0
        )
        check_out = timezone.now().replace(
            hour=self.check_out_time.hour,
            minute=self.check_out_time.minute,
            second=0
        )
        
        # Calculate duration
        duration = check_out - check_in
        hours = duration.total_seconds() / 3600
        
        return round(hours, 2)
    
    @property
    def duration_display(self):
        """Display working hours in HH:MM format"""
        if not self.working_hours:
            return "N/A"
        
        hours = int(self.working_hours)
        minutes = int((self.working_hours - hours) * 60)
        return f"{hours}h {minutes}m"


class AttendanceSettings(models.Model):
    #Organization-wide attendance settings
    organization_name = models.CharField(max_length=200, default="Organization")
    standard_work_start_time = models.TimeField(default=time(9, 0), help_text="Standard work start time (e.g., 9:00 AM)")
    standard_work_end_time = models.TimeField(default=time(17, 0), help_text="Standard work end time (e.g., 5:00 PM)")
    standard_work_hours_per_day = models.DecimalField(max_digits=4, decimal_places=2, default=8.0, help_text="Standard working hours per day")
    late_threshold_minutes = models.IntegerField(default=15, help_text="Minutes of grace period before marked as late")   
    half_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=4.0, help_text="Minimum hours for half day")
    weekend_days = models.CharField(max_length=50, default='Saturday,Sunday', help_text="Weekend days (comma-separated)")    
    auto_mark_weekends = models.BooleanField(default=True, help_text="Automatically mark weekends")    
    auto_mark_leaves = models.BooleanField(default=True, help_text="Automatically mark approved leaves")    
    require_check_out = models.BooleanField(default=True, help_text="Require employees to check out")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Attendance Settings'
        verbose_name_plural = 'Attendance Settings'
    
    def __str__(self):
        return f"Attendance Settings - {self.organization_name}"
    
    @classmethod
    def get_settings(cls):
        #Get or create attendance setting
        settings, created = cls.objects.get_or_create(pk=1)
        return settings
    
    def is_weekend(self, date):
       #Check if given date is a weekend
        weekend_days = [day.strip() for day in self.weekend_days.split(',')]
        day_name = date.strftime('%A')
        return day_name in weekend_days

class Holiday(models.Model):
    #Public holidays
    name = models.CharField(max_length=200, help_text="Holiday name")    
    date = models.DateField(unique=True, help_text="Holiday date")
    description = models.TextField(blank=True, help_text="Holiday description")
    is_mandatory = models.BooleanField(default=True, help_text="Whether this is a mandatory holiday") 
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['date']
        verbose_name = 'Holiday'
        verbose_name_plural = 'Holidays'
    
    def __str__(self):
        return f"{self.name} - {self.date}"

class AttendanceSummary(models.Model):
    # Monthly attendance summary for employees
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='attendance_summaries')
    month = models.IntegerField(help_text="Month (1-12)")
    year = models.IntegerField(help_text="Year")
    total_working_days = models.IntegerField(default=0, help_text="Total working days in month")
    days_present = models.IntegerField(default=0, help_text="Days present")
    days_absent = models.IntegerField(default=0, help_text="Days absent") 
    days_late = models.IntegerField(default=0, help_text="Days late")    
    days_on_leave = models.IntegerField(default=0, help_text="Days on leave") 
    days_half_day = models.IntegerField( default=0, help_text="Half days")
    total_working_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0, help_text="Total working hours")    
    total_overtime_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0, help_text="Total overtime hours")    
    attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Attendance percentage")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-year', '-month', 'employee']
        verbose_name = 'Attendance Summary'
        verbose_name_plural = 'Attendance Summaries'
        unique_together = ['employee', 'month', 'year']
    
    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.month}/{self.year}"
    
    def calculate_percentage(self):
        #Calculate attendance percentage
        if self.total_working_days > 0:
            self.attendance_percentage = (self.days_present / self.total_working_days) * 100
        else:
            self.attendance_percentage = 0
        return self.attendance_percentage