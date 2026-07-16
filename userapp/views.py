from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash, logout
from main.models import UserProfile
from adminapp.models import Book
from .models import Cart, CartItem
from main.forms import UserProfileForm, UserUpdateForm, ChangePasswordForm
import logging
import stripe
from django.conf import settings
from django.urls import reverse

# Set up logging
logger = logging.getLogger(__name__)


@login_required
def user_dashboard(request):
    """User dashboard view"""
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    context = {
        'user': user,
        'profile': profile,
    }
    
    return render(request, 'userdash.html', context)


@login_required
def user_profile(request):
    """User profile view"""
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    context = {
        'user': user,
        'profile': profile,
    }
    
    return render(request, 'userprofile.html', context)


@login_required
def edit_user_profile(request):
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
            return redirect('userapp:profile')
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
def user_cart(request):
    """User cart view (authenticated only)"""
    user = request.user
    cart = Cart.objects.filter(user=user, status='open').first()
    items = []
    total = 0.0
    if cart:
        items = [
            {
                'id': ci.book.id,
                'name': ci.book.title,
                'author': ci.book.author,
                'price': float(ci.unit_price),
                'quantity': ci.quantity,
                'subtotal': float(ci.subtotal),
            }
            for ci in cart.items.select_related('book').all()
        ]
        total = float(cart.total_amount)

    context = {
        'user': user,
        'cart_items': items,
        'total_amount': total,
    }
    return render(request, 'usercart.html', context)


@login_required
def change_user_password(request):
    """Change password view"""
    if request.method == 'POST':
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('userapp:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ChangePasswordForm(request.user)
    
    context = {
        'form': form,
    }
    
    return render(request, 'change_password.html', context)


@login_required
def add_to_cart(request, book_id):
    """Add a book to the authenticated user's DB cart and redirect to cart"""
    book = get_object_or_404(Book, id=book_id)
    cart, _ = Cart.objects.get_or_create(user=request.user, status='open')
    unit_price = book.discounted_price or book.original_price
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        book=book,
        defaults={'quantity': 1, 'unit_price': unit_price}
    )
    if not created:
        item.quantity += 1
        item.save()

    messages.success(request, f"Added '{book.title}' to your cart.")
    return redirect('userapp:cart')


@login_required
def buy_now(request, book_id):
    """Add the book to DB cart (quantity 1) and redirect to checkout"""
    book = get_object_or_404(Book, id=book_id)
    cart, _ = Cart.objects.get_or_create(user=request.user, status='open')
    unit_price = book.discounted_price or book.original_price
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        book=book,
        defaults={'quantity': 1, 'unit_price': unit_price}
    )
    if not created and item.quantity < 1:
        item.quantity = 1
        item.save()
    return redirect('userapp:checkout')


@login_required
def cart_item_increment(request, book_id):
    """Increase quantity of a cart item by 1."""
    cart = Cart.objects.filter(user=request.user, status='open').first()
    if not cart:
        return redirect('userapp:cart')
    try:
        item = CartItem.objects.get(cart=cart, book_id=book_id)
        item.quantity += 1
        item.save()
        messages.success(request, f"Increased quantity for '{item.book.title}'.")
    except CartItem.DoesNotExist:
        messages.error(request, 'Item not found in your cart.')
    return redirect('userapp:cart')


@login_required
def cart_item_decrement(request, book_id):
    """Decrease quantity of a cart item by 1; remove if reaches 0."""
    cart = Cart.objects.filter(user=request.user, status='open').first()
    if not cart:
        return redirect('userapp:cart')
    try:
        item = CartItem.objects.get(cart=cart, book_id=book_id)
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
            messages.info(request, f"Decreased quantity for '{item.book.title}'.")
        else:
            title = item.book.title
            item.delete()
            messages.info(request, f"Removed '{title}' from your cart.")
    except CartItem.DoesNotExist:
        messages.error(request, 'Item not found in your cart.')
    return redirect('userapp:cart')


@login_required
def cart_item_remove(request, book_id):
    """Remove an item from the cart regardless of quantity."""
    cart = Cart.objects.filter(user=request.user, status='open').first()
    if not cart:
        return redirect('userapp:cart')
    try:
        item = CartItem.objects.get(cart=cart, book_id=book_id)
        title = item.book.title
        item.delete()
        messages.info(request, f"Removed '{title}' from your cart.")
    except CartItem.DoesNotExist:
        messages.error(request, 'Item not found in your cart.')
    return redirect('userapp:cart')


@login_required
def checkout(request):
    """Create a Stripe Checkout Session for the current cart and redirect."""
    cart = Cart.objects.filter(user=request.user, status='open').first()
    if not cart or cart.items.count() == 0:
        messages.info(request, 'Your cart is empty. Please add items before checking out.')
        return redirect('userapp:cart')

    if not settings.STRIPE_SECRET_KEY or not settings.STRIPE_PUBLIC_KEY:
        messages.error(request, 'Payment is not configured. Please set Stripe keys.')
        return redirect('userapp:cart')

    stripe.api_key = settings.STRIPE_SECRET_KEY

    # Build line items from cart
    line_items = []
    for ci in cart.items.select_related('book').all():
        # Stripe amounts are in the smallest currency unit (e.g., cents)
        unit_amount = int(ci.unit_price * 100)
        line_items.append({
            'price_data': {
                'currency': 'inr',
                'product_data': {
                    'name': ci.book.title,
                    'description': f"Author: {ci.book.author}",
                },
                'unit_amount': unit_amount,
            },
            'quantity': ci.quantity,
        })

    try:
        success_url = request.build_absolute_uri('/user/checkout/success/')
        cancel_url = request.build_absolute_uri('/user/checkout/cancel/')
        session = stripe.checkout.Session.create(
            mode='payment',
            payment_method_types=['card'],
            line_items=line_items,
            success_url=success_url + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=cancel_url,
            customer_email=request.user.email if request.user.email else None,
        )
        return redirect(session.url, code=303)
    except Exception as e:
        logger.error(f"Stripe session creation failed: {e}")
        messages.error(request, 'Unable to start payment. Please try again later.')
        return redirect('userapp:cart')


@login_required
def checkout_success(request):
    """Display a simple success page. Optionally mark cart as checked_out."""
    messages.success(request, 'Payment succeeded! Thank you for your purchase.')
    # Mark cart as checked out
    cart = Cart.objects.filter(user=request.user, status='open').first()
    if cart:
        cart.status = 'checked_out'
        cart.save()
    return render(request, 'checkout_success.html')


@login_required
def checkout_cancel(request):
    """Display a simple cancel page and keep cart open."""
    messages.info(request, 'Payment was cancelled. Your cart is still available.')
    return render(request, 'checkout_cancel.html')


@login_required
def my_orders(request):
    """List the user's past orders (checked out carts) with their items."""
    orders = (
        Cart.objects
        .filter(user=request.user, status='checked_out')
        .prefetch_related('items__book')
        .order_by('-updated_at')
    )

    order_list = []
    for order in orders:
        items = [
            {
                'title': ci.book.title,
                'author': ci.book.author,
                'quantity': ci.quantity,
                'unit_price': float(ci.unit_price),
                'subtotal': float(ci.subtotal),
                'cover': getattr(ci.book, 'cover_image', None).url if getattr(ci.book, 'cover_image', None) else None,
            }
            for ci in order.items.all()
        ]
        order_list.append({
            'id': order.id,
            'placed_at': order.updated_at,
            'total': float(order.total_amount),
            'items': items,
        })

    context = {
        'orders': order_list,
    }
    return render(request, 'my_orders.html', context)


@login_required
def logout_confirm(request):
    """Show a confirmation page to log out. On POST, redirect to the global logout view."""
    if request.method == 'POST':
        # Perform logout here to ensure consistent redirect
        logout(request)
        messages.success(request, 'You have been logged out.')
        return redirect('index')
    return render(request, 'logout_confirm.html')
