from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from employees.models import Employee, Department
from .models import ActivityLog, Announcement, Position
from django.contrib import messages

# Create your views here.
@login_required
def dashboard_view(request):
    #Main dashboard view with statistics and recent activities
    user = request.user
    # Get date ranges
    today = timezone.now().date()
    this_month_start = today.replace(day=1)
    # Initialize context
    context = {'user': user, 'today': today,}
    # Role-based statistics
    if user.can_manage_employees():
        # Admin and HR Staff see full statistics
        
        # Total employees (excluding admin accounts)
        total_employees = Employee.objects.filter(is_active=True).count()
        # Total users by role
        role_distribution = User.objects.values('role').annotate(
            count=Count('id')
        ).order_by('role')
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
        
        # For future modules - these will be populated when modules are created
        context.update({
            'pending_leaves': 0,  # Will be from leave_management app
            'approved_leaves': 0,
            'attendance_today': 0,  # Will be from attendance app
        })
        
        # Recent activities (last 20)
        recent_activities = ActivityLog.objects.select_related('user').all()[:20]
        context['recent_activities'] = recent_activities
        
    else:
        # Regular employees see their own statistics
        context.update({
            'my_leave_requests': 0,  # Will be populated from leave_management
            'my_attendance_this_month': 0,  # Will be from attendance
            'my_pending_requests': 0,
        })
        
        # Activities related to this user
        recent_activities = ActivityLog.objects.filter(
            user=user
        ).select_related('user')[:10]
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
        stats = {
            'my_requests': 0,
            'my_attendance': 0,
            'notifications': 0,
            'profile_completion': calculate_profile_completion(user),
        }
    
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
        'filters': {
            'type': activity_type,
            'date_from': date_from,
            'date_to': date_to,
            'search': search_query,
        }
    }
    
    return render(request, 'dashboard/activity_log.html', context)

# Employee CRUD Views
from django.shortcuts import get_object_or_404

def employee_list_view(request):
    employees = Employee.objects.filter(is_active=True)
    return render(request, 'employees/employee_list.html', {'employees': employees})

def employee_create_view(request):
    return render(request, 'employees/employee_form.html')

def employee_detail_view(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    return render(request, 'employees/employee_detail.html', {'employee': employee})

def employee_update_view(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    return render(request, 'employees/employee_form.html', {'employee': employee})

def employee_delete_view(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    return redirect('employee_list')


# Department Views
def department_list_view(request):
    departments = Department.objects.filter(is_active=True)
    return render(request, 'employees/department_list.html', {'departments': departments})

def department_create_view(request):
    return render(request, 'employees/department_form.html')

def department_update_view(request, pk):
    department = get_object_or_404(Department, pk=pk)
    return render(request, 'employees/department_form.html', {'department': department})


# Position Views
def position_list_view(request):
    positions = Position.objects.filter(is_active=True)
    return render(request, 'employees/position_list.html', {'positions': positions})

def position_create_view(request):
    return render(request, 'employees/position_form.html')

def position_update_view(request, pk):
    position = get_object_or_404(Position, pk=pk)
    return render(request, 'employees/position_form.html', {'position': position})
