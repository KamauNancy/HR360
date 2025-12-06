from django.shortcuts import render
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from calendar import monthrange
from employees.models import Employee
from .models import AttendanceRecord, AttendanceSettings, Holiday, AttendanceSummary
from .forms import (AttendanceMarkForm, BulkAttendanceForm, AttendanceSearchForm,CheckInForm, CheckOutForm, MonthYearForm)
from dashboard.utils import log_attendance_marked

# Create your views here.
# ==================== Attendance List & Dashboard ====================
@login_required
def attendance_list_view(request):
    #List attendance records
    # Get employee profile if exists
    try:
        employee = request.user.employee_profile
    except:
        employee = None
    
    # Base queryset
    if request.user.can_manage_attendance():
        # HR/Admin see all records
        records = AttendanceRecord.objects.select_related('employee', 'employee__department', 'marked_by').all()
    else:
        # Regular employees see only their own
        if employee:
            records = AttendanceRecord.objects.filter(employee=employee).select_related('employee', 'marked_by')
        else:
            records = AttendanceRecord.objects.none()
            messages.warning(request, 'You do not have an employee profile linked.')
    
    # Apply filters
    search_query = request.GET.get('search')
    if search_query and request.user.can_manage_attendance():
        records = records.filter(
            Q(employee__first_name__icontains=search_query) |
            Q(employee__last_name__icontains=search_query) |
            Q(employee__employee_id__icontains=search_query)
        )
    
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        records = records.filter(date__gte=date_from)
    if date_to:
        records = records.filter(date__lte=date_to)
    
    status_filter = request.GET.get('status')
    if status_filter:
        records = records.filter(status=status_filter)
    
    department_filter = request.GET.get('department')
    if department_filter and request.user.can_manage_attendance():
        records = records.filter(employee__department_id=department_filter)
    
    form = AttendanceSearchForm(request.GET)
    
    # Calculate statistics
    today = timezone.now().date()
    stats = {
        'total': records.count(),
        'today_present': records.filter(date=today, status=AttendanceRecord.Status.PRESENT).count(),
        'today_absent': records.filter(date=today, status=AttendanceRecord.Status.ABSENT).count(),
        'today_late': records.filter(date=today, is_late=True).count(),
    }    
    context = {'records': records[:100], 'form': form, 'stats': stats, 'employee': employee, 'today': today,}
    
    return render(request, 'attendance/attendance_list.html', context)

# ==================== Mark Attendance ====================
@login_required
def attendance_mark_view(request):
    #Mark attendance for an employee (HR/Admin only)
    if not request.user.can_manage_attendance():
        messages.error(request, 'You do not have permission to mark attendance.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = AttendanceMarkForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.marked_by = request.user
            record.save()
            
            log_attendance_marked(request, record.date, record.employee.get_full_name())
            
            messages.success(
                request,
                f'Attendance marked for {record.employee.get_full_name()} on {record.date}'
            )
            return redirect('attendance_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = AttendanceMarkForm()
    
    context = {'form': form, 'action': 'Mark',}
    
    return render(request, 'attendance/attendance_form.html', context)

@login_required
def attendance_bulk_mark_view(request):
    # Bulk mark attendance (HR/Admin only)
    if not request.user.can_manage_attendance():
        messages.error(request, 'You do not have permission to mark attendance.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = BulkAttendanceForm(request.POST)
        if form.is_valid():
            date = form.cleaned_data['date']
            department = form.cleaned_data.get('department')
            status = form.cleaned_data.get('mark_all_as')
            
            # Get employees
            employees = Employee.objects.filter(is_active=True)
            if department:
                employees = employees.filter(department=department)
            
            marked_count = 0
            for employee in employees:
                # Check if already marked
                existing = AttendanceRecord.objects.filter(employee=employee, date=date).first()
                
                if not existing and status:
                    AttendanceRecord.objects.create(employee=employee, date=date, status=status, marked_by=request.user)
                    marked_count += 1
            
            messages.success(request, f'Bulk attendance marked for {marked_count} employees.')
            return redirect('attendance_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BulkAttendanceForm()
    
    context = {'form': form,}
    
    return render(request, 'attendance/bulk_attendance.html', context)

# ==================== Employee Self Check-In/Out ====================
@login_required
def attendance_checkin_view(request):
    #Employee check-in
    try:
        employee = request.user.employee_profile
    except:
        messages.error(request, 'You need an employee profile to check in.')
        return redirect('dashboard')
    
    today = timezone.now().date()
    now = timezone.now().time()
    
    # Check if already checked in today
    existing = AttendanceRecord.objects.filter(employee=employee, date=today).first()
    
    if existing and existing.check_in_time:
        messages.warning(request, 'You have already checked in today.')
        return redirect('attendance_list')
    
    if request.method == 'POST':
        form = CheckInForm(request.POST)
        if form.is_valid():
            notes = form.cleaned_data.get('notes', '')
            
            if existing:
                # Update existing record
                existing.check_in_time = now
                existing.status = AttendanceRecord.Status.PRESENT
                if notes:
                    existing.notes = notes
                existing.save()
            else:
                # Create new record
                AttendanceRecord.objects.create(
                    employee=employee, date=today, check_in_time=now, status=AttendanceRecord.Status.PRESENT, notes=notes, marked_by=request.user
                )
            
            messages.success(request, f'Checked in successfully at {now.strftime("%I:%M %p")}')
            return redirect('attendance_list')
    else:
        form = CheckInForm()
    
    context = {'form': form, 'employee': employee, 'now': now,}
    
    return render(request, 'attendance/checkin.html', context)

@login_required
def attendance_checkout_view(request):
    #Employee check-out
    try:
        employee = request.user.employee_profile
    except:
        messages.error(request, 'You need an employee profile to check out.')
        return redirect('dashboard')
    
    today = timezone.now().date()
    now = timezone.now().time()
    
    # Get today's attendance record
    record = AttendanceRecord.objects.filter(employee=employee, date=today).first()
    
    if not record:
        messages.error(request, 'You need to check in first.')
        return redirect('attendance_checkin')
    
    if not record.check_in_time:
        messages.error(request, 'You need to check in first.')
        return redirect('attendance_checkin')
    
    if record.check_out_time:
        messages.warning(request, 'You have already checked out today.')
        return redirect('attendance_list')
    
    if request.method == 'POST':
        form = CheckOutForm(request.POST)
        if form.is_valid():
            notes = form.cleaned_data.get('notes', '')
            
            record.check_out_time = now
            if notes:
                record.notes += f"\nCheck-out notes: {notes}" if record.notes else notes
            record.save()
            
            messages.success(
                request,
                f'Checked out successfully at {now.strftime("%I:%M %p")}. '
                f'Total hours: {record.duration_display}'
            )
            return redirect('attendance_list')
    else:
        form = CheckOutForm()
    
    context = {'form': form, 'record': record, 'employee': employee, 'now': now,}
    
    return render(request, 'attendance/checkout.html', context)

# ==================== Reports ====================
@login_required
def attendance_monthly_report_view(request):
    # Monthly attendance report
    if not request.user.can_manage_attendance():
        # Regular employees see their own report
        try:
            employee = request.user.employee_profile
            employees = [employee]
        except:
            messages.error(request, 'You need an employee profile.')
            return redirect('dashboard')
    else:
        # HR/Admin see all employees
        employees = Employee.objects.filter(is_active=True)
    
    # Get month and year from form
    if request.method == 'GET' and request.GET:
        form = MonthYearForm(request.GET)
        if form.is_valid():
            month = int(form.cleaned_data['month'])
            year = int(form.cleaned_data['year'])
        else:
            month = timezone.now().month
            year = timezone.now().year
    else:
        month = timezone.now().month
        year = timezone.now().year
        form = MonthYearForm(initial={'month': month, 'year': year})
    
    # Get or create summaries
    summaries = []
    for employee in employees:
        summary, created = AttendanceSummary.objects.get_or_create(employee=employee, month=month, year=year)
        
        if created or request.GET.get('refresh'):
            # Calculate summary
            summary = calculate_monthly_summary(employee, month, year)
        
        summaries.append(summary)
    
    context = {'form': form, 'summaries': summaries, 'month': month, 'year': year,'month_name': datetime(year, month, 1).strftime('%B'),}
    
    return render(request, 'attendance/monthly_report.html', context)

def calculate_monthly_summary(employee, month, year):
    #Calculate monthly attendance summary for an employee
    # Get or create summary
    summary, created = AttendanceSummary.objects.get_or_create(employee=employee, month=month, year=year)
    
    # Get all records for the month
    records = AttendanceRecord.objects.filter(employee=employee, date__month=month, date__year=year)
    
    # Calculate statistics
    summary.total_working_days = monthrange(year, month)[1]  # Days in month
    summary.days_present = records.filter(status=AttendanceRecord.Status.PRESENT).count()
    summary.days_absent = records.filter(status=AttendanceRecord.Status.ABSENT).count()
    summary.days_late = records.filter(is_late=True).count()
    summary.days_on_leave = records.filter(status=AttendanceRecord.Status.ON_LEAVE).count()
    summary.days_half_day = records.filter(status=AttendanceRecord.Status.HALF_DAY).count()
    
    # Calculate total hours
    total_hours = 0
    total_overtime = 0
    for record in records:
        if record.working_hours:
            total_hours += float(record.working_hours)
        if record.overtime_hours:
            total_overtime += float(record.overtime_hours)
    
    summary.total_working_hours = total_hours
    summary.total_overtime_hours = total_overtime
    
    # Calculate percentage
    summary.calculate_percentage()
    summary.save()
    
    return summary

# ==================== My Attendance Dashboard ====================
@login_required
def my_attendance_view(request):
    #Employee's personal attendance dashboard
    try:
        employee = request.user.employee_profile
    except:
        messages.error(request, 'You need an employee profile.')
        return redirect('dashboard')
    
    today = timezone.now().date()
    current_month = today.month
    current_year = today.year
    
    # Get today's record
    today_record = AttendanceRecord.objects.filter(employee=employee, date=today).first()
    
    # Get current month summary
    summary, created = AttendanceSummary.objects.get_or_create(employee=employee, month=current_month, year=current_year)
    
    if created:
        summary = calculate_monthly_summary(employee, current_month, current_year)
    
    # Recent records
    recent_records = AttendanceRecord.objects.filter(employee=employee).order_by('-date')[:10]
    
    context = {'employee': employee, 'today_record': today_record, 'summary': summary, 'recent_records': recent_records, 'today': today,}
    
    return render(request, 'attendance/my_attendance.html', context)