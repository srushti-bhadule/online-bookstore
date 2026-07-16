from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from main.models import Enquiry
from .models import Category, Book


# ------------------ Dashboard ------------------
def admindash(request):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    # Get statistics for dashboard
    from django.db.models import Count
    from main.models import User
    
    books_count = Book.objects.count()
    categories_count = Category.objects.count()
    enquiries_count = Enquiry.objects.count()
    users_count = User.objects.filter(user_type='user').count()

    context = {
        'admin_username': admin_username,
        'books_count': books_count,
        'categories_count': categories_count,
        'enquiries_count': enquiries_count,
        'users_count': users_count,
    }
    return render(request, 'admindash.html', context)


# ------------------ Enquiry Management ------------------
def viewenqs(request):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    enquiries = Enquiry.objects.all()
    context = {
        'admin_username': admin_username,
        'enquiries': enquiries
    }
    return render(request, 'viewenqs.html', context)


def delete_enquiry(request, enquiry_id):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    enquiry = get_object_or_404(Enquiry, id=enquiry_id)
    enquiry.delete()
    messages.success(request, "Enquiry deleted successfully.")
    return redirect('adminapp:viewenqs')


# ------------------ Category Management ------------------
def addcat(request):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')

        if name:
            category = Category(name=name, description=description)
            category.save()
            messages.success(request, "Category added successfully.")
            return redirect('adminapp:viewcat')
        else:
            messages.error(request, "Category name cannot be empty.")

    context = {
        'admin_username': admin_username
    }
    return render(request, 'addcat.html', context)


def viewcat(request):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    categories = Category.objects.all()
    context = {
        'admin_username': admin_username,
        'categories': categories
    }
    return render(request, 'viewcat.html', context)


# ------------------ Book Management ------------------
def addbook(request):
    cats = Category.objects.all()  # fetch categories for dropdown

    if request.method == "POST":
        title = request.POST.get("title")
        author = request.POST.get("author")
        
        language = request.POST.get("language")
        pages = request.POST.get("pages")
        category_id = request.POST.get("category")
        stock = request.POST.get("stock")
        discounted_price = request.POST.get("discounted_price")
        original_price = request.POST.get("original_price")
        cover_image = request.FILES.get("cover_image")

        try:
            category = Category.objects.get(id=category_id)

            book = Book(
                title=title,
                author=author,
               
                language=language,
                pages=pages,
                category=category,
                stock=stock,
                discounted_price=discounted_price if discounted_price else None,
                original_price=original_price,
                cover_image=cover_image
            )
            book.save()
            messages.success(request, "✅ Book added successfully!")
            return redirect("adminapp:addbook")
        except Category.DoesNotExist:
            messages.error(request, "❌ Invalid category selected!")

    return render(request, "addbook.html", {"cats": cats})



# ---------------- LIST BOOKS ----------------
def booklist(request):
    books = Book.objects.all()
    return render(request, "booklist.html", {"books": books})




def viewbook(request):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    books = Book.objects.all()
    context = {
        'admin_username': admin_username,
        'books': books
    }
    return render(request, 'viewbook.html', context)


# ------------------ Edit and Delete Functions ------------------
def edit_book(request, book_id):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    book = get_object_or_404(Book, id=book_id)
    categories = Category.objects.all()

    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        language = request.POST.get('language')
        pages = request.POST.get('pages')
        category_id = request.POST.get('category')
        stock = request.POST.get('stock')
        discounted_price = request.POST.get('discounted_price')
        original_price = request.POST.get('original_price')
        cover_image = request.FILES.get('cover_image')

        try:
            category = Category.objects.get(id=category_id)
            
            book.title = title
            book.author = author
            book.language = language
            book.pages = pages
            book.category = category
            book.stock = stock
            book.discounted_price = discounted_price if discounted_price else None
            book.original_price = original_price
            
            if cover_image:
                book.cover_image = cover_image
                
            book.save()
            messages.success(request, "✅ Book updated successfully!")
            return redirect('adminapp:viewbook')
        except Category.DoesNotExist:
            messages.error(request, "❌ Invalid category selected!")

    context = {
        'admin_username': admin_username,
        'book': book,
        'categories': categories
    }
    return render(request, 'edit_book.html', context)


def delete_book(request, book_id):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    book = get_object_or_404(Book, id=book_id)
    book.delete()
    messages.success(request, "✅ Book deleted successfully!")
    return redirect('adminapp:viewbook')


def edit_category(request, category_id):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    category = get_object_or_404(Category, id=category_id)

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')

        if name:
            category.name = name
            category.description = description
            category.save()
            messages.success(request, "✅ Category updated successfully!")
            return redirect('adminapp:viewcat')
        else:
            messages.error(request, "❌ Category name cannot be empty.")

    context = {
        'admin_username': admin_username,
        'category': category
    }
    return render(request, 'edit_category.html', context)


def delete_category(request, category_id):
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    category = get_object_or_404(Category, id=category_id)
    
    # Check if category has books
    if Book.objects.filter(category=category).exists():
        messages.error(request, "❌ Cannot delete category. It contains books.")
        return redirect('adminapp:viewcat')
    
    category.delete()
    messages.success(request, "✅ Category deleted successfully!")
    return redirect('adminapp:viewcat')


# ------------------ Admin Password Change ------------------
def change_admin_password(request):
    """Allow an authenticated admin/staff/superuser to change their password from admin dashboard."""
    admin_username = request.session.get('admin_username')
    if not admin_username:
        messages.error(request, "Please log in first.")
        return redirect('adminlogin')

    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Keep the admin logged in
            messages.success(request, '✅ Password updated successfully!')
            return redirect('adminapp:admindash')
        else:
            messages.error(request, '❌ Please correct the errors below.')
    else:
        form = PasswordChangeForm(request.user)

    context = {
        'admin_username': admin_username,
        'form': form,
    }
    return render(request, 'change_admin_password.html', context)
