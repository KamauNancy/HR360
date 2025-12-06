from django.db import models
from django.conf import settings
from django.core.validators import RegexValidator
from django.utils import timezone

# Create your models here.
class Department(models.Model):
    #Department/Division within the organization
    name = models.CharField(max_length=100, unique=True, help_text="Department name")
    code = models.CharField(max_length=10, unique=True, help_text="Department code (e.g., IT, HR, FIN)")
    description = models.TextField(blank=True, help_text="Department description")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_departments', help_text="Department manager")
    is_active = models.BooleanField(default=True, help_text="Whether department is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Department'
        verbose_name_plural = 'Departments'
    
    def __str__(self):
        return f"{self.name} ({self.code})"
    
    @property
    def employee_count(self):
       #Get number of employees in department
        return self.employees.filter(is_active=True).count()

class Position(models.Model):
    #Job positions/titles within the organization
    title = models.CharField(max_length=100, unique=True, help_text="Position title")
    code = models.CharField(max_length=10, unique=True, help_text="Position code")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='positions', help_text="Department this position belongs to")
    description = models.TextField(blank=True, help_text="Position description and responsibilities")
    salary_range_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Minimum salary for this position")
    salary_range_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Maximum salary for this position")
    is_active = models.BooleanField(default=True, help_text="Whether position is currently active")  
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['title']
        verbose_name = 'Position'
        verbose_name_plural = 'Positions'
    
    def __str__(self):
        return f"{self.title} - {self.department.name}"

class Employee(models.Model):
    #Employee information and records  
    class EmploymentStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'
        PROBATION = 'PROBATION', 'Probation'
        SUSPENDED = 'SUSPENDED', 'Suspended'
        TERMINATED = 'TERMINATED', 'Terminated'
        RESIGNED = 'RESIGNED', 'Resigned'
    
    class Gender(models.TextChoices):
        MALE = 'M', 'Male'
        FEMALE = 'F', 'Female'
        OTHER = 'O', 'Other'
    
    class MaritalStatus(models.TextChoices):
        SINGLE = 'SINGLE', 'Single'
        MARRIED = 'MARRIED', 'Married'
        DIVORCED = 'DIVORCED', 'Divorced'
        WIDOWED = 'WIDOWED', 'Widowed'
    
    # Link to user account (optional - not all employees may have login access)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee_profile',
        help_text="Associated user account"
    )
    
    # Basic Information
    employee_id = models.CharField(max_length=20, unique=True, help_text="Unique employee ID") 
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    middle_name = models.CharField(max_length=50, blank=True)
    date_of_birth = models.DateField(help_text="Employee's date of birth") 
    gender = models.CharField(max_length=1, choices=Gender.choices)
    marital_status = models.CharField(max_length=10, choices=MaritalStatus.choices, default=MaritalStatus.SINGLE)
    
    # Contact Information
    email = models.EmailField(unique=True)
    phone_number = models.CharField(
        max_length=15,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Phone number must be entered in format: '+999999999'"
            )
        ]
    )
    
    alternate_phone = models.CharField(
        max_length=15,
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Phone number must be entered in format: '+999999999'"
            )
        ]
    )
    
    # Address
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default='Kenya')
    
    # Employment Details
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='employees')
    position = models.ForeignKey(Position, on_delete=models.PROTECT, related_name='employees')
    employment_status = models.CharField(max_length=20, choices=EmploymentStatus.choices, default=EmploymentStatus.ACTIVE)
    date_joined = models.DateField(help_text="Date employee joined the organization")
    date_left = models.DateField(null=True, blank=True, help_text="Date employee left the organization")
    salary = models.DecimalField(max_digits=10, decimal_places=2, help_text="Current salary")
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_relationship = models.CharField(max_length=50)
    emergency_contact_phone = models.CharField(
        max_length=15,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Phone number must be entered in format: '+999999999'"
            )
        ]
    )
    
    # Documents
    profile_photo = models.ImageField(upload_to='employee_photos/', null=True, blank=True, help_text="Employee photo")
    cv_document = models.FileField(upload_to='employee_cvs/', null=True, blank=True, help_text="Employee CV/Resume")
    id_document = models.FileField(upload_to='employee_documents/', null=True, blank=True, help_text="ID document (passport, national ID, etc.)")
    
    # Additional Information
    notes = models.TextField(blank=True, help_text="Additional notes about the employee")
    is_active = models.BooleanField(default=True, help_text="Whether employee record is active")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='employees_created')
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'
        indexes = [
            models.Index(fields=['employee_id']),
            models.Index(fields=['email']),
            models.Index(fields=['employment_status']),
        ]
    
    def __str__(self):
        return f"{self.employee_id} - {self.get_full_name()}"
    
    def get_full_name(self):
        #Return employee's full name
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        #Calculate employee's age
        today = timezone.now().date()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )
    
    @property
    def years_of_service(self):
        """Calculate years of service"""
        
        today = timezone.now().date()
        if self.date_left:
            end_date = self.date_left
        else:
            end_date = today
        
        years = end_date.year - self.date_joined.year - (
            (end_date.month, end_date.day) < (self.date_joined.month, self.date_joined.day)
        )
        return years
    
class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    activity_type = models.CharField(max_length=100)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    class ActivityType(models.TextChoices):
        LOGIN = 'login', 'Login'
        LOGOUT = 'logout', 'Logout'
        UPDATE = 'update', 'Update'
        DELETE = 'delete', 'Delete'

    def __str__(self):
        return f"{self.user} - {self.activity_type} at {self.timestamp}"

class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_active = models.BooleanField(default=True)
    priority = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.title
