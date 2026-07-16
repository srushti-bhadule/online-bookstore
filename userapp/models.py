from django.db import models
from django.utils import timezone
from decimal import Decimal
from django.conf import settings


class Cart(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('checked_out', 'Checked Out'),
        ('abandoned', 'Abandoned'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='carts')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Cart({self.user.username}, {self.status})"

    @property
    def total_amount(self) -> Decimal:
        return sum((item.subtotal for item in self.items.all()), Decimal('0.00'))


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    book = models.ForeignKey('adminapp.Book', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('cart', 'book')
        ordering = ['-added_at']

    def __str__(self):
        return f"{self.book.title} x {self.quantity}"

    @property
    def subtotal(self) -> Decimal:
        return (self.unit_price or Decimal('0.00')) * Decimal(self.quantity)
