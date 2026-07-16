from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.utils.translation import gettext_lazy as _
from .models import User, UserProfile, Enquiry, LoginHistory, PasswordResetRequest
from django.utils import timezone


class UserProfileInline(admin.StackedInline):
    """Inline admin for UserProfile"""
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


class LoginHistoryInline(admin.TabularInline):
    """Inline admin for LoginHistory"""
    model = LoginHistory
    extra = 0
    readonly_fields = ['login_time', 'logout_time', 'ip_address', 'user_agent', 'success', 'failure_reason']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


class PasswordResetRequestInline(admin.TabularInline):
    """Inline admin for PasswordResetRequest"""
    model = PasswordResetRequest
    extra = 0
    readonly_fields = ['created_at', 'expires_at', 'used', 'ip_address']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin interface"""
    inlines = [UserProfileInline, LoginHistoryInline, PasswordResetRequestInline]
    
    list_display = [
        'username', 'email', 'first_name', 'last_name', 'user_type', 
        'is_active', 'is_staff', 'is_superuser', 'date_joined', 'last_login'
    ]
    
    list_filter = [
        'user_type', 'is_active', 'is_staff', 'is_superuser', 
        'is_email_verified', 'date_joined', 'last_login'
    ]
    
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {
            'fields': (
                'first_name', 'last_name', 'email', 'phone_number', 
                'date_of_birth', 'profile_picture', 'bio'
            )
        }),
        (_('Account Type'), {'fields': ('user_type',)}),
        (_('Permissions'), {
            'fields': (
                'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'
            ),
        }),
        (_('Security'), {
            'fields': (
                'is_email_verified', 'email_verification_token', 
                'password_reset_token', 'password_reset_expires',
                'failed_login_attempts', 'account_locked_until'
            ),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'email', 'first_name', 'last_name', 
                'user_type', 'password1', 'password2'
            ),
        }),
    )
    
    readonly_fields = [
        'last_login', 'date_joined', 'failed_login_attempts', 
        'account_locked_until', 'email_verification_token', 
        'password_reset_token', 'password_reset_expires'
    ]
    
    actions = ['activate_users', 'deactivate_users', 'unlock_accounts', 'reset_failed_logins']
    
    def activate_users(self, request, queryset):
        """Activate selected users"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} users have been activated.')
    activate_users.short_description = "Activate selected users"
    
    def deactivate_users(self, request, queryset):
        """Deactivate selected users"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} users have been deactivated.')
    deactivate_users.short_description = "Deactivate selected users"
    
    def unlock_accounts(self, request, queryset):
        """Unlock selected user accounts"""
        for user in queryset:
            user.unlock_account()
        self.message_user(request, f'{queryset.count()} user accounts have been unlocked.')
    unlock_accounts.short_description = "Unlock selected user accounts"
    
    def reset_failed_logins(self, request, queryset):
        """Reset failed login attempts for selected users"""
        for user in queryset:
            user.reset_failed_login_attempts()
        self.message_user(request, f'Failed login attempts reset for {queryset.count()} users.')
    reset_failed_logins.short_description = "Reset failed login attempts"


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin interface for UserProfile"""
    list_display = [
        'user', 'city', 'state', 'country', 'profile_visibility', 
        'newsletter_subscription', 'created_at'
    ]
    
    list_filter = [
        'profile_visibility', 'newsletter_subscription', 
        'email_notifications', 'sms_notifications', 'country'
    ]
    
    search_fields = ['user__username', 'user__email', 'city', 'state', 'country']
    
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (_('User'), {'fields': ('user',)}),
        (_('Location'), {
            'fields': ('address', 'city', 'state', 'country', 'postal_code')
        }),
        (_('Social Media'), {
            'fields': ('website', 'linkedin', 'twitter', 'facebook')
        }),
        (_('Preferences'), {
            'fields': (
                'newsletter_subscription', 'email_notifications', 
                'sms_notifications', 'profile_visibility'
            )
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    """Admin interface for Enquiry"""
    list_display = ['name', 'email', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['name', 'email', 'message']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Contact Information', {
            'fields': ('name', 'email')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_processed']
    
    def mark_as_processed(self, request, queryset):
        """Mark enquiries as processed"""
        updated = queryset.update(updated_at=timezone.now())
        self.message_user(request, f'{updated} enquiries have been marked as processed.')
    mark_as_processed.short_description = "Mark selected enquiries as processed"


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    """Admin interface for LoginHistory"""
    list_display = [
        'user', 'login_time', 'logout_time', 'ip_address', 
        'success', 'failure_reason'
    ]
    
    list_filter = ['success', 'login_time', 'ip_address']
    search_fields = ['user__username', 'user__email', 'ip_address']
    readonly_fields = ['user', 'login_time', 'ip_address', 'user_agent', 'success', 'failure_reason']
    
    fieldsets = (
        ('User', {'fields': ('user',)}),
        ('Login Details', {
            'fields': ('login_time', 'logout_time', 'ip_address', 'user_agent')
        }),
        ('Status', {
            'fields': ('success', 'failure_reason')
        }),
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(PasswordResetRequest)
class PasswordResetRequestAdmin(admin.ModelAdmin):
    """Admin interface for PasswordResetRequest"""
    list_display = [
        'user', 'created_at', 'expires_at', 'used', 'ip_address'
    ]
    
    list_filter = ['used', 'created_at', 'expires_at']
    search_fields = ['user__username', 'user__email', 'token']
    readonly_fields = ['user', 'token', 'created_at', 'ip_address']
    
    fieldsets = (
        ('User', {'fields': ('user',)}),
        ('Reset Details', {
            'fields': ('token', 'created_at', 'expires_at', 'used')
        }),
        ('Request Info', {
            'fields': ('ip_address',)
        }),
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


# Customize admin site
admin.site.site_header = "Book Haven Administration"
admin.site.site_title = "Book Haven Admin"
admin.site.index_title = "Welcome to Book Haven Administration"