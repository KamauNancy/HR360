from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from employees.models import Employee, Department
from leave_management.models import LeaveRequest
from attendance.models import AttendanceRecord
from .models import ActivityLog, Announcement
from django.contrib import messages

# Create your views here.
@login_required
def dashboard_view(request):
    user = request.user
    
    # Get date ranges
    today = timezone.now().date()
    this_month_start = today.replace(day=1)
    
    # Initialize context
    context = {'user': user,'today': today,}
    
    # Role-based statistics
    if user.can_manage_employees():
        # Admin and HR Staff see full statistics
        
        # Total employees (excluding admin accounts)
        total_employees = Employee.objects.filter(is_active=True).count()
        
        # Total users by role
        role_distribution = User.objects.values('role').annotate(count=Count('id')).order_by('role')
        
        # Total departments
        total_departments = Department.objects.filter(is_active=True).count()
        
        # Recent user registrations (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        new_employees_count = Employee.objects.filter(
            created_at__gte=thirty_days_ago
        ).count()
        
        context.update({
            'total_employees': total_employees,
            'total_users': User.objects.filter(is_active=True).count(),
            'role_distribution': role_distribution,
            'new_employees_count': new_employees_count,
            'total_departments': total_departments,
        })
        
        # Leave statistics
        pending_leaves = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count()
        approved_leaves = LeaveRequest.objects.filter(status=LeaveRequest.Status.APPROVED, start_date__gte=this_month_start).count()
        
        # Attendance statistics
        attendance_today = AttendanceRecord.objects.filter(
            date=today,
            status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE]
        ).count()
        
        context.update({'pending_leaves': pending_leaves, 'approved_leaves': approved_leaves,'attendance_today': attendance_today,})
        
        # Recent activities (last 20)
        recent_activities = ActivityLog.objects.select_related('user').all()[:20]
        context['recent_activities'] = recent_activities
        
    else:
        # Regular employees see their own statistics
        try:
            employee = user.employee_profile
            my_leave_requests = LeaveRequest.objects.filter(employee=employee).count()
            my_pending_requests = LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.PENDING).count()
            my_attendance_this_month = AttendanceRecord.objects.filter(
                employee=employee,
                date__month=this_month_start.month,
                date__year=this_month_start.year,
                status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE]
            ).count()
        except:
            my_leave_requests = 0
            my_pending_requests = 0
            my_attendance_this_month = 0
        
        context.update({'my_leave_requests': my_leave_requests, 'my_attendance_this_month': my_attendance_this_month,
                        'my_pending_requests': my_pending_requests,})
        
        # Activities related to this user
        recent_activities = ActivityLog.objects.filter(user=user).select_related('user')[:10]
        context['recent_activities'] = recent_activities
    
    # Active announcements for all users
    active_announcements = Announcement.objects.filter(
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    ).order_by('-priority', '-created_at')[:5]
    
    context['announcements'] = active_announcements
    
    # Quick stats cards data
    context['quick_stats'] = get_quick_stats(user)
    
    return render(request, 'dashboard/dashboard.html', context)

def get_quick_stats(user):
    # Get quick statistics for dashboard cards
    stats = {
        'total_users': User.objects.filter(is_active=True).count(),
        'active_today': 0,  # Will be from attendance
        'pending_actions': 0,  # Pending leaves + other approvals
        'recent_activities': ActivityLog.objects.count(),
    }
    
    if not user.can_manage_employees():
        # Employee-specific stats
        stats = {'my_requests': 0, 'my_attendance': 0, 'notifications': 0, 'profile_completion': calculate_profile_completion(user),}
    
    return stats

def calculate_profile_completion(user):
    #Calculate user profile completion percentage
    fields = [user.first_name, user.last_name, user.email, user.phone_number, user.employee_id,]
    completed = sum(1 for field in fields if field)
    total = len(fields)
    
    # Add bonus for profile picture
    if user.profile_picture:
        completed += 1
        total += 1
    
    percentage = (completed / total) * 100
    return round(percentage)

@login_required
def activity_log_view(request):
    #View all activity logs (HR Staff and Admin only)
    if not request.user.can_manage_employees():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    activities = ActivityLog.objects.select_related('user').all()
    
    # Filter by activity type
    activity_type = request.GET.get('type')
    if activity_type:
        activities = activities.filter(activity_type=activity_type)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if date_from:
        activities = activities.filter(timestamp__date__gte=date_from)
    if date_to:
        activities = activities.filter(timestamp__date__lte=date_to)
    
    # Search by user
    search_query = request.GET.get('search')
    if search_query:
        activities = activities.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    context = {
        'activities': activities[:100],  # Limit to 100 for performance
        'activity_types': ActivityLog.ActivityType.choices,
        'filters': {'type': activity_type, 'date_from': date_from, 'date_to': date_to, 'search': search_query,}
    }
    
    return render(request, 'dashboard/activity_log.html', context)