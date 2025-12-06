from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .forms import UserLoginForm, UserRegistrationForm, UserProfileUpdateForm, UserManagementForm
from .models import User
from dashboard.utils import log_login, log_logout, log_user_account_created, log_user_account_updated

# Create your views here.
def landing_page_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    return render(request, 'index.html')

@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Automatically log in the user
            login(request, user)
            
            messages.success(request,f'Welcome to HR360, {user.get_full_name()}! Your account has been created successfully.')
            return redirect('dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'accounts/register.html', {'form': form})

@require_http_methods(["GET", "POST"])
def login_view(request):
    #Handle user login
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                log_login(request)  # Log the login activity
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
                
                # Redirect based on role
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()
    
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    #Handle user logout
    log_logout(request)  # Log the logout activity
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('index')

@login_required
def profile_view(request):
    #Display and update user profile
    if request.method == 'POST':
        form = UserProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileUpdateForm(instance=request.user)
    
    context = {'form': form, 'user': request.user}
    return render(request, 'accounts/profile.html', context)

@login_required
def user_list_view(request):
    #List all users (HR Staff and Admin only)
    if not request.user.can_manage_employees():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    users = User.objects.all().order_by('-date_joined')
    
    # Filter by role if specified
    role_filter = request.GET.get('role')
    if role_filter:
        users = users.filter(role=role_filter)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        users = users.filter(
            username__icontains=search_query
        ) | users.filter(
            first_name__icontains=search_query
        ) | users.filter(
            last_name__icontains=search_query
        ) | users.filter(
            employee_id__icontains=search_query
        )
    
    context = {'users': users, 'role_choices': User.Role.choices, 'current_filter': role_filter, 'search_query': search_query}
    return render(request, 'accounts/user_list.html', context)

@login_required
def user_create_view(request):
    #Create new user (HR Staff and Admin only)
    if not request.user.can_manage_employees():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_user_account_created(request, user)  # Log user creation
            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'accounts/user_form.html', {'form': form, 'action': 'Create'})

@login_required
def user_update_view(request, pk):
    #Update existing user (HR Staff and Admin only)
    if not request.user.can_manage_employees():
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        form = UserManagementForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            log_user_account_updated(request, user)  # Log user update
            messages.success(request, f'User {user.username} updated successfully!')
            return redirect('user_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserManagementForm(instance=user)
    
    return render(request, 'accounts/user_form.html', {'form': form, 'action': 'Update', 'user': user})

@login_required
def user_delete_view(request, pk):
    #Delete user (Admin only)
    if not request.user.is_admin:
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, pk=pk)
    
    # Prevent self-deletion
    if user == request.user:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('user_list')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User {username} has been deleted.')
        return redirect('user_list')
    
    return render(request, 'accounts/user_confirm_delete.html', {'user_to_delete': user})