from django import forms
from .models import Employee, Department, Position

class DepartmentForm(forms.ModelForm):
   # Form for creating/updating departments
    class Meta:
        model = Department
        fields = ['name', 'code', 'description', 'manager', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., IT'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'manager': forms.Select(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PositionForm(forms.ModelForm):
    #Form for creating/updating positions
    class Meta:
        model = Position
        fields = ['title', 'code', 'department', 'description', 'salary_range_min', 'salary_range_max', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'salary_range_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'salary_range_max': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class EmployeeForm(forms.ModelForm):
    #Form for creating/updating employees
    class Meta:
        model = Employee
        fields = [
            'employee_id',
            'first_name',
            'middle_name',
            'last_name',
            'date_of_birth',
            'gender',
            'marital_status',
            'email',
            'phone_number',
            'alternate_phone',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'country',
            'department',
            'position',
            'employment_status',
            'date_joined',
            'date_left',
            'salary',
            'emergency_contact_name',
            'emergency_contact_relationship',
            'emergency_contact_phone',
            'profile_photo',
            'cv_document',
            'id_document',
            'notes',
            'user',
            'is_active'
        ]
        
        widgets = {
            'employee_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., EMP001'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'middle_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'marital_status': forms.Select(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+254712345678'}),
            'alternate_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+254712345678'}),
            'address_line1': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'position': forms.Select(attrs={'class': 'form-control'}),
            'employment_status': forms.Select(attrs={'class': 'form-control'}),
            'date_joined': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_left': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'salary': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_relationship': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+254712345678'}),
            'profile_photo': forms.FileInput(attrs={'class': 'form-control'}),
            'cv_document': forms.FileInput(attrs={'class': 'form-control'}),
            'id_document': forms.FileInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'user': forms.Select(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        
        labels = {
            'employee_id': 'Employee ID',
            'date_of_birth': 'Date of Birth',
            'phone_number': 'Primary Phone',
            'alternate_phone': 'Alternate Phone',
            'cv_document': 'CV/Resume',
            'id_document': 'ID Document',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make user field optional during employee creation
        self.fields['user'].required = False
        self.fields['user'].queryset = self.fields['user'].queryset.filter(employee_profile__isnull=True)


class EmployeeSearchForm(forms.Form):
    #Form for searching and filtering employees
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name, ID, or email...'
        })
    )
    
    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True),
        required=False,
        empty_label='All Departments',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    employment_status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Statuses')] + list(Employee.EmploymentStatus.choices),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    gender = forms.ChoiceField(
        required=False,
        choices=[('', 'All Genders')] + list(Employee.Gender.choices),
        widget=forms.Select(attrs={'class': 'form-control'})
    )