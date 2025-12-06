from django.db import models

from django.contrib.auth.models import AbstractUser

# Create your models here.
class User(AbstractUser):
    """
    Custom User model with role-based access control
    Roles: ADMIN, HR_STAFF, EMPLOYEE
    """
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrator'
        HR_STAFF = 'HR_STAFF', 'HR Staff'
        EMPLOYEE = 'EMPLOYEE', 'Employee'

    role = models.CharField(max_length=20,choices=Role.choices, default=Role.EMPLOYEE, help_text="User role in the system")
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True, help_text="Unique employee identification number")
    phone_number = models.CharField(max_length=15, blank=True, help_text="Contact phone number")
    profile_picture = models.ImageField(upload_to='profile_pictures/', null=True, blank=True, help_text="User profile picture")
    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    is_active =models.BooleanField(default=True, help_text="Designates whether this user account is active")

    class Meta:
        ordering = ['-date_joined']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"
    
    def get_full_name(self):
        full_name= f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.username
    
    @property
    def is_admin(self):
        #To check if user is an administrator
        return self.role==self.Role.ADMIN
    @property
    def is_hr_staff(self):
        #To check if user is HR staff
        return self.role == self.Role.HR_STAFF
    @property
    def is_regular_employee(self):
        return self.role in [self.Role.ADMIN, self.Role.HR_STAFF]
    
    def can_manage_employees(self):
        #Check if user can manage employee records
        return self.role in [self.Role.ADMIN, self.Role.HR_STAFF]
    
    def can_approve_leaves(self):
        #Check if user can approve leave requests
        return self.role in [self.Role.ADMIN, self.Role.HR_STAFF]
    
    def can_manage_attendance(self):
       #Check if user can manage attendance
        return self.role in [self.Role.ADMIN, self.Role.HR_STAFF]

    

