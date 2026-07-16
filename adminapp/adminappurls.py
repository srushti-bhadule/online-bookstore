from django.urls import path
from . import views   

app_name = 'adminapp'

urlpatterns = [
    path('admindash/', views.admindash, name='admindash'),
    path('viewenqs/', views.viewenqs, name='viewenqs'),
    path('delete-enquiry/<int:enquiry_id>/', views.delete_enquiry, name='delete_enquiry'),
    path('addcat/', views.addcat, name='addcat'),
    path('viewcat/', views.viewcat, name='viewcat'),
    path('addbook/', views.addbook, name='addbook'),
    path('viewbook/', views.viewbook, name='viewbook'),
    # Book management URLs
    path('edit-book/<int:book_id>/', views.edit_book, name='edit_book'),
    path('delete-book/<int:book_id>/', views.delete_book, name='delete_book'),
    # Category management URLs
    path('edit-category/<int:category_id>/', views.edit_category, name='edit_category'),
    path('delete-category/<int:category_id>/', views.delete_category, name='delete_category'),
    # Admin account
    path('change-admin-password/', views.change_admin_password, name='change_admin_password'),
]
