# Utility Functions for Dashboard
from .models import ActivityLog

def get_client_ip(request):
   # Get the client's IP address from the request
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_user_activity(request, activity_type, description):
    """
    Create an activity log entry
    
    Usage:
        from dashboard.utils import log_user_activity
        log_user_activity(request, ActivityLog.ActivityType.USER_LOGIN, 
                         f"{request.user.username} logged in")
    """
    ip_address = get_client_ip(request)
    
    ActivityLog.log_activity(
        user=request.user if request.user.is_authenticated else None,
        activity_type=activity_type,
        description=description,
        ip_address=ip_address
    )

def log_login(request):
   #Log user login
    log_user_activity(
        request,
        ActivityLog.ActivityType.USER_LOGIN,
        f"{request.user.get_full_name()} logged into the system"
    )

def log_logout(request):
    #Log user logout
    log_user_activity(
        request,
        ActivityLog.ActivityType.USER_LOGOUT,
        f"{request.user.get_full_name()} logged out"
    )

def log_employee_created(request, employee):
    #Log employee creation
    log_user_activity(
        request,
        ActivityLog.ActivityType.EMPLOYEE_CREATED,
        f"Created employee record for {employee.first_name} {employee.last_name}"
    )

def log_employee_updated(request, employee):
   #Log employee update
    log_user_activity(
        request,
        ActivityLog.ActivityType.EMPLOYEE_UPDATED,
        f"Updated employee record for {employee.first_name} {employee.last_name}"
    )

def log_employee_deleted(request, employee_name):
   #Log employee deletion
    log_user_activity(
        request,
        ActivityLog.ActivityType.EMPLOYEE_DELETED,
        f"Deleted employee record for {employee_name}"
    )

def log_leave_request(request, leave):
    #Log leave request submission
    log_user_activity(
        request,
        ActivityLog.ActivityType.LEAVE_REQUEST,
        f"Submitted leave request from {leave.start_date} to {leave.end_date}"
    )

def log_leave_approved(request, leave):
    #Log leave approval
    log_user_activity(
        request,
        ActivityLog.ActivityType.LEAVE_APPROVED,
        f"Approved leave request for {leave.employee.get_full_name()}"
    )

def log_leave_rejected(request, leave):
    #Log leave rejection
    log_user_activity(
        request,
        ActivityLog.ActivityType.LEAVE_REJECTED,
        f"Rejected leave request for {leave.employee.get_full_name()}"
    )

def log_attendance_marked(request, date, employee_name):
    #Log attendance marking
    log_user_activity(
        request,
        ActivityLog.ActivityType.ATTENDANCE_MARKED,
        f"Marked attendance for {employee_name} on {date}"
    )

def log_user_account_created(request, new_user):
    #Log new user account creation
    log_user_activity(
        request,
        ActivityLog.ActivityType.USER_CREATED,
        f"Created user account for {new_user.get_full_name()} ({new_user.username})"
    )

def log_user_account_updated(request, updated_user):
    #Log user account update
    log_user_activity(
        request,
        ActivityLog.ActivityType.USER_UPDATED,
        f"Updated user account for {updated_user.get_full_name()}"
    )