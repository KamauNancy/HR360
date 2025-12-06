from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import LeaveRequest, LeaveType, LeaveBalance

class LeaveRequestForm(forms.ModelForm):
    #Form for creating/updating leave requests
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'is_half_day', 'reason', 'attachment']
        widgets = {
            'leave_type': forms.Select(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'is_half_day': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'leave_type': 'Type of Leave',
            'start_date': 'Start Date',
            'end_date': 'End Date',
            'is_half_day': 'Half Day Leave',
            'reason': 'Reason for Leave',
            'attachment': 'Supporting Document (Optional)',
        }
        help_texts = {
            'start_date': 'When does your leave start?',
            'end_date': 'When does your leave end?',
            'is_half_day': 'Check this for half-day leave',
            'reason': 'Please provide a reason for your leave request',
            'attachment': 'Upload medical certificate or other supporting documents',
        }
    
    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee
        
        # Filter only active leave types
        self.fields['leave_type'].queryset = LeaveType.objects.filter(is_active=True)
        
        # Set minimum date to today
        today = timezone.now().date()
        self.fields['start_date'].widget.attrs['min'] = today.isoformat()
        self.fields['end_date'].widget.attrs['min'] = today.isoformat()
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        leave_type = cleaned_data.get('leave_type')
        is_half_day = cleaned_data.get('is_half_day')
        
        # Validate dates
        if start_date and end_date:
            if end_date < start_date:
                raise ValidationError("End date must be after or equal to start date")
            
            # Validate start date is not in the past
            if start_date < timezone.now().date():
                raise ValidationError("Leave cannot start in the past")
        
        # Validate half day
        if is_half_day and start_date != end_date:
            raise ValidationError("Half-day leave must have the same start and end date")
        
        # Check leave balance if employee is provided
        if self.employee and leave_type and start_date and end_date:
            # Calculate days
            from .models import LeaveRequest
            temp_request = LeaveRequest(
                start_date=start_date,
                end_date=end_date,
                is_half_day=is_half_day
            )
            days_requested = temp_request.calculate_leave_days()
            
            # Get or create leave balance for current year
            year = start_date.year
            try:
                balance = LeaveBalance.objects.get(
                    employee=self.employee,
                    leave_type=leave_type,
                    year=year
                )
                
                if days_requested > balance.available_days:
                    raise ValidationError(
                        f"Insufficient leave balance. Available: {balance.available_days} days, "
                        f"Requested: {days_requested} days"
                    )
            except LeaveBalance.DoesNotExist:
                # No balance record yet, allow the request
                pass
        
        return cleaned_data

class LeaveReviewForm(forms.ModelForm):
    #Form for HR to review leave requests
    class Meta:
        model = LeaveRequest
        fields = ['status', 'review_comments']       
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'review_comments': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }       
        labels = {
            'status': 'Decision',
            'review_comments': 'Comments',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show APPROVED and REJECTED options
        self.fields['status'].choices = [
            (LeaveRequest.Status.APPROVED, 'Approve'),
            (LeaveRequest.Status.REJECTED, 'Reject'),
        ]

class LeaveSearchForm(forms.Form):
    #Form for searching and filtering leave requests
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by employee name or ID...'
        })
    )
    
    leave_type = forms.ModelChoiceField(
        queryset=LeaveType.objects.filter(is_active=True),
        required=False,
        empty_label='All Leave Types',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Statuses')] + list(LeaveRequest.Status.choices),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'placeholder': 'From Date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'placeholder': 'To Date'
        })
    )

class LeaveTypeForm(forms.ModelForm):
    #Form for creating/updating leave types
    class Meta:
        model = LeaveType
        fields = ['name', 'code', 'description', 'default_days', 'is_paid', 'requires_approval', 'color', 'is_active']   
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., AL, SL'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'requires_approval': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'color': forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class LeaveBalanceForm(forms.ModelForm):
    # Form for managing leave balances
    class Meta:
        model = LeaveBalance
        fields = ['employee', 'leave_type', 'year', 'total_days']        
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-control'}),
            'leave_type': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_days': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default year to current year
        if not self.instance.pk:
            self.fields['year'].initial = timezone.now().year