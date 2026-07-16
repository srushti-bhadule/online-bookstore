from django.contrib import admin
from .models import Category, Book

# Register your models here.


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description')
    search_fields = ('name',)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'category', 'original_price', 'stock')
    list_filter = ('category', 'language')
    search_fields = ('title', 'author')