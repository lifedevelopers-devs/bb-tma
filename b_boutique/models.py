from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=200, verbose_name="Tovar nomi")
    price = models.DecimalField(max_digits=10, verbose_name="Narxi", decimal_places=2)
    sizes = models.CharField(max_length=100, default="S, M, L, XL, 2XL, 3XL", verbose_name="Razmer")
    image = models.ImageField(upload_to="products/", verbose_name="Rasmi", blank=True, null=True)
    stock = models.PositiveIntegerField(default=1, verbose_name="Omborda: ")
    is_sold = models.BooleanField(default=False, verbose_name="Sotildi(Omborda yo'q)")
    created_at = models.DateTimeField(verbose_name="Chiqarilgan vaqti", auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.stock == 0:
            self.is_sold = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} {self.price}"


class Order(models.Model):
    DELIVERY_CHOICES = [
        ('delivery', 'Yetkazib berish'),
        ('pickup', 'Olib ketish'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Mahsulot")
    customer_name = models.CharField(max_length=200, verbose_name="Mijoz ismi")
    customer_phone = models.CharField(max_length=20, verbose_name="Telefon")
    size = models.CharField(max_length=10, verbose_name="Razmer")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Soni")
    delivery_type = models.CharField(max_length=20, choices=DELIVERY_CHOICES, verbose_name="Yetkazib berish turi")
    delivery_date = models.CharField(max_length=100, verbose_name="Kun/Soat", blank=True, null=True)
    delivery_address = models.TextField(blank=True, verbose_name="Yetkazib berish manzili")
    customer_note = models.TextField(blank=True, verbose_name="Izoh")
    is_confirmed = models.BooleanField(default=False, verbose_name="Tasdiqlangan")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Buyurtma vaqti")

    def __str__(self):
        return f"{self.customer_name} - {self.product.name}"
