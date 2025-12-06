from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.utils import timezone
from employees.models import Employee
from .models import LeaveRequest, LeaveType, LeaveBalance, LeaveHistory
from .forms import LeaveRequestForm, LeaveReviewForm, LeaveSearchForm
from dashboard.utils import log_leave_request, log_leave_approved, log_leave_rejected

# Create your views here.

# ==================== Leave Request Views ====================
@login_required
def leave_list_view(request):
    #List leave requests (filtered by role)
    user = request.user
    # Get employee profile if exists
    try:
        employee = request.user.employee_profile
    except:
        employee = None
    # Base queryset
    if user.can_manage_employees():
        # HR/Admin see all requests
        leave_requests = LeaveRequest.objects.select_related(
            'employee', 'leave_type', 'reviewed_by'
        ).all()
    else:
        # Regular employees see only their own
        if employee:
            leave_requests = LeaveRequest.objects.filter(
                employee=employee
            ).select_related('employee', 'leave_type', 'reviewed_by')
        else:
            leave_requests = LeaveRequest.objects.none()
            messages.warning(request, 'You do not have an employee profile linked.')
    
    # Apply filters
    search_query = request.GET.get('search')
    if search_query and user.can_manage_employees():
        leave_requests = leave_requests.filter(
            Q(employee__first_name__icontains=search_query) |
            Q(employee__last_name__icontains=search_query) |
            Q(employee__employee_id__icontains=search_query)
        )
    
    leave_type_filter = request.GET.get('leave_type')
    if leave_type_filter:
        leave_requests = leave_requests.filter(leave_type_id=leave_type_filter)
    
    status_filter = request.GET.get('status')
    if status_filter:
        leave_requests = leave_requests.filter(status=status_filter)
    
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        leave_requests = leave_requests.filter(start_date__gte=date_from)
    if date_to:
        leave_requests = leave_requests.filter(end_date__lte=date_to)
    
    form = LeaveSearchForm(request.GET)
    
    # Calculate statistics
    stats = {
        'total': leave_requests.count(),
        'pending': leave_requests.filter(status=LeaveRequest.Status.PENDING).count(),
        'approved': leave_requests.filter(status=LeaveRequest.Status.APPROVED).count(),
        'rejected': leave_requests.filter(status=LeaveRequest.Status.REJECTED).count(),
    }    
    context = {'leave_requests': leave_requests, 'form': form, 'stats': stats, 'employee': employee,}

    return render(request, 'leave_management/leave_list.html', context)

@login_required
def leave_detail_view(request, pk):
    #View detailed leave request information
    leave_request = get_object_or_404(
        LeaveRequest.objects.select_related('employee', 'leave_type', 'reviewed_by'),
        pk=pk
    )    
    # Check permissions
    if not request.user.can_manage_employees():
        try:
            if leave_request.employee != request.user.employee_profile:
                messages.error(request, 'You do not have permission to view this leave request.')
                return redirect('leave_list')
        except:
            messages.error(request, 'You do not have permission to view this leave request.')
            return redirect('leave_list')
    
    # Get leave history
    history = leave_request.history.all()
    context = {'leave_request': leave_request, 'history': history,}    
    return render(request, 'leave_management/leave_detail.html', context)

@login_required
def leave_create_view(request):
    # Create new leave request
    # Get employee profile
    try:
        employee = request.user.employee_profile
    except:
        messages.error(request, 'You need an employee profile to request leave.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST, request.FILES, employee=employee)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.employee = employee
            
            # Calculate days
            leave_request.days_requested = leave_request.calculate_leave_days()
            leave_request.save()
            
            # Create history entry
            LeaveHistory.objects.create(
                leave_request=leave_request,
                action='Submitted',
                performed_by=request.user,
                comments='Leave request submitted'
            )
            
            # Update leave balance (add to pending)
            year = leave_request.start_date.year
            balance, created = LeaveBalance.objects.get_or_create(
                employee=employee,
                leave_type=leave_request.leave_type,
                year=year,
                defaults={'total_days': leave_request.leave_type.default_days}
            )
            balance.pending_days += float(leave_request.days_requested)
            balance.save()
            
            # Log activity
            log_leave_request(request, leave_request)
            
            messages.success(request, 'Leave request submitted successfully!')
            return redirect('leave_detail', pk=leave_request.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LeaveRequestForm(employee=employee)
    
    # Get leave balances
    current_year = timezone.now().year
    balances = LeaveBalance.objects.filter(
        employee=employee,
        year=current_year
    ).select_related('leave_type')
    
    context = {'form': form, 'action': 'Create', 'balances': balances,}
    
    return render(request, 'leave_management/leave_form.html', context)

@login_required
def leave_update_view(request, pk):
    # Update leave request (only if pending)
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    # Check permissions
    try:
        if leave_request.employee != request.user.employee_profile:
            messages.error(request, 'You can only edit your own leave requests.')
            return redirect('leave_list')
    except:
        messages.error(request, 'Permission denied.')
        return redirect('leave_list')
    
    # Can only edit pending requests
    if leave_request.status != LeaveRequest.Status.PENDING:
        messages.error(request, 'You can only edit pending leave requests.')
        return redirect('leave_detail', pk=pk)
    
    if request.method == 'POST':
        # Remove old pending days
        year = leave_request.start_date.year
        try:
            balance = LeaveBalance.objects.get(
                employee=leave_request.employee,
                leave_type=leave_request.leave_type,
                year=year
            )
            balance.pending_days -= float(leave_request.days_requested)
            balance.save()
        except LeaveBalance.DoesNotExist:
            pass
        
        form = LeaveRequestForm(
            request.POST,
            request.FILES,
            instance=leave_request,
            employee=leave_request.employee
        )
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.days_requested = leave_request.calculate_leave_days()
            leave_request.save()
            
            # Add new pending days
            balance, created = LeaveBalance.objects.get_or_create(
                employee=leave_request.employee,
                leave_type=leave_request.leave_type,
                year=year,
                defaults={'total_days': leave_request.leave_type.default_days}
            )
            balance.pending_days += float(leave_request.days_requested)
            balance.save()
            
            # Create history entry
            LeaveHistory.objects.create(
                leave_request=leave_request,
                action='Updated',
                performed_by=request.user,
                comments='Leave request updated'
            )
            
            messages.success(request, 'Leave request updated successfully!')
            return redirect('leave_detail', pk=leave_request.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LeaveRequestForm(instance=leave_request, employee=leave_request.employee)
    
    context = {
        'form': form,
        'action': 'Update',
        'leave_request': leave_request,
    }
    
    return render(request, 'leave_management/leave_form.html', context)


@login_required
def leave_cancel_view(request, pk):
    # Cancel leave request
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    # Check permissions
    try:
        if leave_request.employee != request.user.employee_profile:
            messages.error(request, 'You can only cancel your own leave requests.')
            return redirect('leave_list')
    except:
        messages.error(request, 'Permission denied.')
        return redirect('leave_list')
    
    # Check if can be cancelled
    if not leave_request.can_be_cancelled:
        messages.error(request, 'This leave request cannot be cancelled.')
        return redirect('leave_detail', pk=pk)
    
    if request.method == 'POST':
        # Update balance
        year = leave_request.start_date.year
        try:
            balance = LeaveBalance.objects.get(
                employee=leave_request.employee,
                leave_type=leave_request.leave_type,
                year=year
            )
            
            if leave_request.status == LeaveRequest.Status.PENDING:
                balance.pending_days -= float(leave_request.days_requested)
            elif leave_request.status == LeaveRequest.Status.APPROVED:
                balance.used_days -= float(leave_request.days_requested)
            
            balance.save()
        except LeaveBalance.DoesNotExist:
            pass
        
        leave_request.status = LeaveRequest.Status.CANCELLED
        leave_request.save()
        
        # Create history entry
        LeaveHistory.objects.create(
            leave_request=leave_request,
            action='Cancelled',
            performed_by=request.user,
            comments='Leave request cancelled by employee'
        )
        
        messages.success(request, 'Leave request cancelled successfully.')
        return redirect('leave_list')
    
    context = {
        'leave_request': leave_request,
    }
    
    return render(request, 'leave_management/leave_confirm_cancel.html', context)

@login_required
def leave_review_view(request, pk):
    # Review leave request (HR/Admin only)
    if not request.user.can_approve_leaves():
        messages.error(request, 'You do not have permission to review leave requests.')
        return redirect('dashboard')
    
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    # Can only review pending requests
    if leave_request.status != LeaveRequest.Status.PENDING:
        messages.error(request, 'This leave request has already been reviewed.')
        return redirect('leave_detail', pk=pk)
    
    if request.method == 'POST':
        form = LeaveReviewForm(request.POST, instance=leave_request)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.reviewed_by = request.user
            leave_request.reviewed_at = timezone.now()
            leave_request.save()
            
            # Update balance
            year = leave_request.start_date.year
            balance = LeaveBalance.objects.get(
                employee=leave_request.employee,
                leave_type=leave_request.leave_type,
                year=year
            )
            
            # Remove from pending
            balance.pending_days -= float(leave_request.days_requested)
            
            if leave_request.status == LeaveRequest.Status.APPROVED:
                # Add to used
                balance.used_days += float(leave_request.days_requested)
                action = 'Approved'
                log_leave_approved(request, leave_request)
                messages.success(request, f'Leave request approved for {leave_request.employee.get_full_name()}')
            else:
                action = 'Rejected'
                log_leave_rejected(request, leave_request)
                messages.info(request, f'Leave request rejected for {leave_request.employee.get_full_name()}')
            
            balance.save()
            
            # Create history entry
            LeaveHistory.objects.create(
                leave_request=leave_request,
                action=action,
                performed_by=request.user,
                comments=leave_request.review_comments
            )
            
            return redirect('leave_detail', pk=leave_request.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LeaveReviewForm(instance=leave_request)
    
    context = {'form': form, 'leave_request': leave_request,}
    
    return render(request, 'leave_management/leave_review.html', context)

@login_required
def leave_balance_view(request):
    #View leave balances
    try:
        employee = request.user.employee_profile
    except:
        messages.error(request, 'You need an employee profile to view leave balances.')
        return redirect('dashboard')
    
    current_year = timezone.now().year
    balances = LeaveBalance.objects.filter(
        employee=employee,
        year=current_year
    ).select_related('leave_type')
    
    # Get leave types with no balance yet
    existing_types = balances.values_list('leave_type_id', flat=True)
    available_types = LeaveType.objects.filter(is_active=True).exclude(id__in=existing_types)
    
    context = {
        'balances': balances,
        'available_types': available_types,
        'current_year': current_year,
        'employee': employee,
    }
    
    return render(request, 'leave_management/leave_balance.html', context)