from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.views import (
    LoginView, LogoutView, PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView
)
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import CreateView, UpdateView, DetailView
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
import logging

from .models import Enquiry, User, UserProfile, LoginHistory, PasswordResetRequest
from adminapp.models import Book
from .forms import (
    CustomUserCreationForm, CustomAuthenticationForm, CustomPasswordResetForm,
    CustomSetPasswordForm, UserProfileForm, UserUpdateForm, ChangePasswordForm
)

# Set up logging
logger = logging.getLogger(__name__)


def index(request):
    """Home page view"""
    return render(request, 'index.html')

@csrf_protect
@sensitive_post_parameters('password')
def user_login(request):
    """Function-based login view authenticating by username or email."""
    if request.method == 'POST':
        username_or_email = request.POST.get('username')
        password = request.POST.get('password')

        user = None
        if username_or_email and password:
            # Try username first
            user = authenticate(request, username=username_or_email, password=password)
            if user is None and '@' in username_or_email:
                # Try email lookup then authenticate with actual username
                try:
                    user_obj = User.objects.get(email=username_or_email)
                    user = authenticate(request, username=user_obj.username, password=password)
                except User.DoesNotExist:
                    user = None

        if user is None:
            # Increment failed attempts if user exists
            try:
                existing = User.objects.get(Q(username=username_or_email) | Q(email=username_or_email))
                existing.increment_failed_login()
            except User.DoesNotExist:
                pass
            messages.error(request, 'Invalid username/email or password.')
            return render(request, 'login.html')

        # Account status checks
        if not user.is_active:
            messages.error(request, 'Your account has been deactivated.')
            return render(request, 'login.html')
        if user.is_account_locked():
            messages.error(request, 'Your account is temporarily locked due to multiple failed login attempts.')
            return render(request, 'login.html')

        # Successful login
        login(request, user)
        user.reset_failed_login_attempts()

        # Remember me handling
        remember = request.POST.get('remember_me')
        if not remember:
            request.session.set_expiry(0)

        messages.success(request, 'Login successful.')

        # Redirect similar to CustomLoginView.get_success_url
        next_url = request.POST.get('next') or request.GET.get('next')
        # For the public login (/login/), always avoid admin destinations.
        if next_url and (
            next_url.startswith('/adminapp') or next_url.startswith('/admin/') or 'adminapp' in next_url
        ):
            next_url = None

        if next_url:
            messages.info(request, f"Redirecting to: {next_url}")
            return redirect(next_url)
        # Always land on user dashboard from /login/
        messages.info(request, "Redirecting to: /user/ (user dashboard)")
        return redirect('userapp:dashboard')

    # GET
    return render(request, 'login.html')


def about(request):
    """About page view"""
    return render(request, 'about.html')


def contact(request):
    """Contact page view with enquiry form"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        
        try:
            enquiry = Enquiry(name=name, email=email, message=message)
            enquiry.save()
            messages.success(request, f"Thank you {name}, your enquiry has been submitted successfully.")
            return redirect('contact')
        except Exception as e:
            logger.error(f"Error saving enquiry: {e}")
            messages.error(request, "Sorry, there was an error submitting your enquiry. Please try again.")
    
    return render(request, 'contact.html')


# Category pages
def category_fiction(request):
    return render(request, 'categories/fiction.html')


def category_science(request):
    return render(request, 'categories/science.html')


def category_self_help(request):
    return render(request, 'categories/self_help.html')


def category_cooking(request):
    return render(request, 'categories/cooking.html')


def featured_books(request):
    """Featured Books aggregated page view"""
    books = Book.objects.all().order_by('-created_at')[:12]

    def latest_in_category(cat_name):
        try:
            return Book.objects.filter(category__name=cat_name).order_by('-created_at').first()
        except Exception:
            return None

    context = {
        'books': books,
        'fiction_book': latest_in_category('Fiction'),
        'science_book': latest_in_category('Science'),
        'cooking_book': latest_in_category('Cooking'),
        'self_help_book': latest_in_category('Self-Help'),
        'technology_book': latest_in_category('Technology'),
        'history_book': latest_in_category('History'),
    }

    return render(request, 'featured_books.html', context)


class UserRegistrationView(CreateView):
    """User registration view"""
    model = User
    form_class = CustomUserCreationForm
    template_name = 'register.html'
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        try:
            with transaction.atomic():
                user = form.save()
                
                # Log the registration
                logger.info(f"New user registered: {user.username} ({user.email})")
                
                # Send welcome email (optional)
                self.send_welcome_email(user)
                
                messages.success(
                    self.request, 
                    f"Account created successfully for {user.username}! Please log in to continue."
                )
                
                return super().form_valid(form)
                
        except Exception as e:
            logger.error(f"Error during user registration: {e}")
            messages.error(
                self.request, 
                "Sorry, there was an error creating your account. Please try again."
            )
            return self.form_invalid(form)
    
    def send_welcome_email(self, user):
        """Send welcome email to new user"""
        try:
            subject = 'Welcome to Book Haven!'
            message = f"""
            Hi {user.first_name},
            
            Welcome to Book Haven! Your account has been created successfully.
            
            Username: {user.username}
            Email: {user.email}
            
            You can now log in to your account and start exploring our collection.
            
            Best regards,
            The Book Haven Team
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Error sending welcome email: {e}")


class CustomLoginView(LoginView):
    """Custom login view with enhanced functionality"""
    form_class = CustomAuthenticationForm
    template_name = 'login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        """Redirect to appropriate page after login"""
        next_url = self.request.GET.get('next')
        if next_url:
            return next_url
        
        # Redirect based on user type
        if self.request.user.user_type == 'admin':
            return reverse_lazy('adminapp:admindash')
        elif self.request.user.user_type == 'staff':
            return reverse_lazy('adminapp:admindash')
        else:
            return reverse_lazy('index')
    
    def form_valid(self, form):
        """Handle successful login"""
        user = form.get_user()
        
        # Reset failed login attempts
        user.reset_failed_login_attempts()
        
        # Update last login IP
        user.last_login_ip = self.get_client_ip()
        user.save()
        
        # Log login history
        LoginHistory.objects.create(
            user=user,
            ip_address=self.get_client_ip(),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            success=True
        )
        
        # Log successful login
        logger.info(f"User logged in successfully: {user.username} from IP: {self.get_client_ip()}")
        
        # Remember me functionality
        if not form.cleaned_data.get('remember_me'):
            self.request.session.set_expiry(0)
        
        return super().form_valid(form)
    
    def form_invalid(self, form):
        """Handle failed login"""
        username = form.cleaned_data.get('username')
        
        if username:
            try:
                # Try to find user by username or email
                if '@' in username:
                    user = User.objects.get(email=username)
                else:
                    user = User.objects.get(username=username)
                
                # Increment failed login attempts
                user.increment_failed_login()
                
                # Log failed login
                LoginHistory.objects.create(
                    user=user,
                    ip_address=self.get_client_ip(),
                    user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
                    success=False,
                    failure_reason='Invalid password'
                )
                
                logger.warning(f"Failed login attempt for user: {user.username} from IP: {self.get_client_ip()}")
                
            except User.DoesNotExist:
                pass
        
        return super().form_invalid(form)
    
    def get_client_ip(self):
        """Get client IP address"""
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip


class CustomLogoutView(LogoutView):
    """Custom logout view"""
    next_page = reverse_lazy('index')
    
    def dispatch(self, request, *args, **kwargs):
        """Handle logout"""
        if request.user.is_authenticated:
            # Log logout
            LoginHistory.objects.filter(
                user=request.user,
                logout_time__isnull=True
            ).update(logout_time=timezone.now())
            
            logger.info(f"User logged out: {request.user.username}")
        
        return super().dispatch(request, *args, **kwargs)


@login_required
def profile(request):
    """User profile view"""
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    context = {
        'user': user,
        'profile': profile,
    }
    
    return render(request, 'profile.html', context)


@login_required
def edit_profile(request):
    """Edit user profile view"""
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, request.FILES, instance=user)
        profile_form = UserProfileForm(request.POST, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        user_form = UserUpdateForm(instance=user)
        profile_form = UserProfileForm(instance=profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    
    return render(request, 'edit_profile.html', context)


@login_required
def change_password(request):
    """Change password view"""
    if request.method == 'POST':
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ChangePasswordForm(request.user)
    
    context = {
        'form': form,
    }
    
    return render(request, 'change_password.html', context)


class CustomPasswordResetView(PasswordResetView):
    """Custom password reset view"""
    template_name = 'password_reset.html'
    email_template_name = 'password_reset_email.html'
    subject_template_name = 'password_reset_subject.txt'
    form_class = CustomPasswordResetForm
    success_url = reverse_lazy('password_reset_done')
    
    def form_valid(self, form):
        """Handle password reset request"""
        email = form.cleaned_data['email']
        try:
            user = User.objects.get(email=email, is_active=True)
            
            # Create password reset request
            reset_request = PasswordResetRequest.objects.create(
                user=user,
                token=self.generate_token(),
                expires_at=timezone.now() + timezone.timedelta(hours=24),
                ip_address=self.get_client_ip()
            )
            
            # Send password reset email
            self.send_password_reset_email(user, reset_request)
            
            logger.info(f"Password reset requested for user: {user.username}")
            
        except User.DoesNotExist:
            pass
        
        return super().form_valid(form)
    
    def generate_token(self):
        """Generate unique token for password reset"""
        import secrets
        return secrets.token_urlsafe(32)
    
    def get_client_ip(self):
        """Get client IP address"""
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip
    
    def send_password_reset_email(self, user, reset_request):
        """Send password reset email"""
        try:
            subject = 'Password Reset Request - Book Haven'
            message = f"""
            Hi {user.first_name},
            
            You have requested to reset your password for your Book Haven account.
            
            Username: {user.username}
            
            To reset your password, please click on the following link:
            {self.request.build_absolute_uri(reverse_lazy('password_reset_confirm', kwargs={'token': reset_request.token}))}
            
            This link will expire in 24 hours.
            
            If you did not request this password reset, please ignore this email.
            
            Best regards,
            The Book Haven Team
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Error sending password reset email: {e}")


class CustomPasswordResetDoneView(PasswordResetDoneView):
    """Custom password reset done view"""
    template_name = 'password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    """Custom password reset confirm view"""
    template_name = 'password_reset_confirm.html'
    form_class = CustomSetPasswordForm
    success_url = reverse_lazy('password_reset_complete')
    
    def get_user(self, uidb64):
        """Get user from token"""
        try:
            token = self.kwargs.get('token')
            reset_request = PasswordResetRequest.objects.get(
                token=token,
                used=False,
                expires_at__gt=timezone.now()
            )
            return reset_request.user
        except (PasswordResetRequest.DoesNotExist, ValidationError):
            return None
    
    def form_valid(self, form):
        """Handle successful password reset"""
        user = form.user
        
        # Mark reset request as used
        try:
            reset_request = PasswordResetRequest.objects.get(
                token=self.kwargs.get('token'),
                user=user
            )
            reset_request.used = True
            reset_request.save()
        except PasswordResetRequest.DoesNotExist:
            pass
        
        # Reset failed login attempts
        user.reset_failed_login_attempts()
        
        logger.info(f"Password reset successful for user: {user.username}")
        
        return super().form_valid(form)


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    """Custom password reset complete view"""
    template_name = 'password_reset_complete.html'


@login_required
def delete_account(request):
    """Delete user account view"""
    if request.method == 'POST':
        user = request.user
        username = user.username
        
        # Log out user
        logout(request)
        
        # Delete user account
        user.delete()
        
        messages.success(request, f'Account for {username} has been deleted successfully.')
        logger.info(f"User account deleted: {username}")
        
        return redirect('index')
    
    return render(request, 'delete_account.html')


# Admin views (keeping existing functionality)
def admin_login(request):
    """Admin login view (keeping existing functionality)"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        try:
            # Authenticate using Django's auth backend
            user = authenticate(request, username=username, password=password)

            if user is None:
                # Try to find the user to increment failed attempts and provide clearer feedback
                try:
                    existing_user = User.objects.get(username=username)
                    existing_user.increment_failed_login()
                except User.DoesNotExist:
                    pass
                messages.error(request, "Invalid username or password.")
            else:
                # Check account status
                if not user.is_active:
                    messages.error(request, "Account is deactivated.")
                elif user.is_account_locked():
                    messages.error(request, "Account is temporarily locked due to multiple failed attempts.")
                # Authorize: allow custom admins and superusers/staff
                elif user.user_type == 'admin' or user.is_superuser or user.is_staff:
                    login(request, user)
                    # Ensure admin dashboard sees the session it expects
                    request.session['admin_username'] = user.username
                    user.reset_failed_login_attempts()
                    messages.success(request, "Admin login successful.")
                    return redirect('adminapp:admindash')
                else:
                    messages.error(request, "You are not authorized to access the admin panel.")
        except Exception:
            messages.error(request, "An unexpected error occurred. Please try again.")

    return render(request, 'adminlogin.html')


# API views for AJAX requests
@login_required
def check_username_availability(request):
    """Check if username is available (AJAX)"""
    username = request.GET.get('username')
    if username:
        is_available = not User.objects.filter(username=username).exists()
        return JsonResponse({'available': is_available})
    return JsonResponse({'error': 'Username parameter required'})


@login_required
def check_email_availability(request):
    """Check if email is available (AJAX)"""
    email = request.GET.get('email')
    if email:
        is_available = not User.objects.filter(email=email).exists()
        return JsonResponse({'available': is_available})
    return JsonResponse({'error': 'Email parameter required'})


@login_required
def get_user_stats(request):
    """Get user statistics (AJAX)"""
    user = request.user
    
    stats = {
        'total_logins': LoginHistory.objects.filter(user=user, success=True).count(),
        'last_login': None,
        'account_age_days': (timezone.now() - user.date_joined).days,
    }
    
    last_login = LoginHistory.objects.filter(user=user, success=True).order_by('-login_time').first()
    if last_login:
        stats['last_login'] = last_login.login_time.strftime('%Y-%m-%d %H:%M:%S')
    
    return JsonResponse(stats)

    