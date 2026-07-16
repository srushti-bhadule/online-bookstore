from django.contrib import admin
from django.urls import path, include
from main.views import (
    index, about, contact, admin_login, UserRegistrationView, user_login,
    CustomLogoutView, profile, edit_profile, change_password, delete_account,
    check_username_availability, check_email_availability, get_user_stats,
    category_fiction, category_science, category_self_help, category_cooking,
    featured_books
)
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, 
    PasswordResetCompleteView
)
from main.forms import CustomPasswordResetForm, CustomSetPasswordForm
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # main app
    path('', index, name='index'),
    path('about/', about, name='about'),
    path('contact/', contact, name='contact'),
    path('featured-books/', featured_books, name='featured_books'),
    # Category pages
    path('categories/fiction/', category_fiction, name='category_fiction'),
    path('categories/science/', category_science, name='category_science'),
    path('categories/self-help/', category_self_help, name='category_self_help'),
    path('categories/cooking/', category_cooking, name='category_cooking'),
    
    # Authentication URLs
    path('login/', user_login, name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('register/', UserRegistrationView.as_view(), name='register'),
    
    # User Profile URLs
    path('profile/', profile, name='profile'),
    path('profile/edit/', edit_profile, name='edit_profile'),
    path('profile/change-password/', change_password, name='change_password'),
    path('profile/delete/', delete_account, name='delete_account'),
    
    # Password Reset URLs
    path('password-reset/', PasswordResetView.as_view(
        template_name='password_reset.html',
        form_class=CustomPasswordResetForm,
        email_template_name='password_reset_email.html',
        subject_template_name='password_reset_subject.txt'
    ), name='password_reset'),
    path('password-reset/done/', PasswordResetDoneView.as_view(
        template_name='password_reset_done.html'
    ), name='password_reset_done'),
    path('password-reset-confirm/<str:token>/', PasswordResetConfirmView.as_view(
        template_name='password_reset_confirm.html',
        form_class=CustomSetPasswordForm
    ), name='password_reset_confirm'),
    path('password-reset-complete/', PasswordResetCompleteView.as_view(
        template_name='password_reset_complete.html'
    ), name='password_reset_complete'),
    
    # API URLs for AJAX requests
    path('api/check-username/', check_username_availability, name='check_username'),
    path('api/check-email/', check_email_availability, name='check_email'),
    path('api/user-stats/', get_user_stats, name='user_stats'),
    
    # custom admin login
    path('adminlogin/', admin_login, name='adminlogin'),

    # user app
    path('user/', include('userapp.urls', namespace='userapp')),

    # admin app
    path('adminapp/', include('adminapp.adminappurls', namespace='adminapp')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)