from django.urls import path
from . import views

app_name = 'userapp'

urlpatterns = [
    path('', views.user_dashboard, name='dashboard'),
    path('profile/', views.user_profile, name='profile'),
    path('profile/edit/', views.edit_user_profile, name='edit_profile'),
    path('cart/', views.user_cart, name='cart'),
    path('cart/add/<int:book_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/inc/<int:book_id>/', views.cart_item_increment, name='cart_item_increment'),
    path('cart/dec/<int:book_id>/', views.cart_item_decrement, name='cart_item_decrement'),
    path('cart/remove/<int:book_id>/', views.cart_item_remove, name='cart_item_remove'),
    path('buy/<int:book_id>/', views.buy_now, name='buy_now'),
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/success/', views.checkout_success, name='checkout_success'),
    path('checkout/cancel/', views.checkout_cancel, name='checkout_cancel'),
    path('change-password/', views.change_user_password, name='change_password'),
    path('orders/', views.my_orders, name='my_orders'),
    path('logout/', views.logout_confirm, name='logout_confirm'),
]
