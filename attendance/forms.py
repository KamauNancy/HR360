from django import forms
from django.utils import timezone
from employees.models import Employee
from .models import AttendanceRecord, Holiday

class AttendanceMarkForm(forms.ModelForm):
    #Form for marking attendance
    class Meta:
        model = AttendanceRecord
        fields = ['employee', 'date', 'status', 'check_in_time', 'check_out_time', 'notes']        
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'check_in_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'check_out_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter only active employees
        self.fields['employee'].queryset = Employee.objects.filter(is_active=True)
        
        # Set default date to today
        if not self.instance.pk:
            self.fields['date'].initial = timezone.now().date()

class BulkAttendanceForm(forms.Form):
    #Form for marking bulk attendance
    date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}), initial=timezone.now().date())
    department = forms.ModelChoiceField(queryset=None, required=False, empty_label='All Departments', widget=forms.Select(attrs={'class': 'form-control'}))
    mark_all_as = forms.ChoiceField(
        choices=[
            ('', 'Select Status'),
            ('PRESENT', 'Present'),
            ('ABSENT', 'Absent'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from employees.models import Department
        self.fields['department'].queryset = Department.objects.filter(is_active=True)

class AttendanceSearchForm(forms.Form):
    # Form for searching attendance records
    search = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search by employee name or ID...'}))
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'placeholder': 'From Date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'placeholder': 'To Date'}))
    status = forms.ChoiceField(required=False, choices=[('', 'All Statuses')] + list(AttendanceRecord.Status.choices), widget=forms.Select(attrs={'class': 'form-control'}))
    department = forms.ModelChoiceField(queryset=None, required=False, empty_label='All Departments', widget=forms.Select(attrs={'class': 'form-control'}))
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from employees.models import Department
        self.fields['department'].queryset = Department.objects.filter(is_active=True)

class CheckInForm(forms.Form):
    #Simple form for employee check-in
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Any notes for today? (Optional)'})
    )

class CheckOutForm(forms.Form):
    # Simple form for employee check-out
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control','rows': 2, 'placeholder': 'End of day notes? (Optional)'})
    )

class HolidayForm(forms.ModelForm):
    #Form for creating/updating holidays
    class Meta:
        model = Holiday
        fields = ['name', 'date', 'description', 'is_mandatory']
        
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_mandatory': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class MonthYearForm(forms.Form):
    # Form for selecting month and year for reports
    month = forms.ChoiceField(
        choices=[
            (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'), (5, 'May'), (6, 'June'), 
            (7, 'July'), (8, 'August'), (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        initial=timezone.now().year
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default month to current month
        if not self.is_bound:
            self.fields['month'].initial = timezone.now().month