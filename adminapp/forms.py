from django import forms
from .models import Book

class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            'title', 'author', 'category', 'original_price',
            'discounted_price', 'stock',
            'language', 'pages', 'cover_image'
        ]
       