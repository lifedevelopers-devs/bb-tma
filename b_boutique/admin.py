from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import Product, Order


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = ['name', 'price', 'stock', 'is_sold', 'image_preview', 'created_at']
    list_editable = ['price', 'stock', 'is_sold']
    list_filter = ['is_sold', 'created_at']
    search_fields = ['name']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'image_preview']

    fieldsets = (
        (None, {
            'fields': ('name', 'price', 'sizes', 'image', 'image_preview', 'stock', 'is_sold')
        }),
        ('Vaqt ma\'lumotlari', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    @display(description='Rasm')
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 100px; height: 100px; object-fit: cover; border-radius: 8px;" />', obj.image.url)
        return 'Rasm yo\'q'


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = ['customer_name', 'product', 'size', 'quantity', 'delivery_type', 'delivery_date', 'is_confirmed', 'created_at']
    list_filter = ['is_confirmed', 'delivery_type', 'created_at']
    search_fields = ['customer_name', 'customer_phone', 'product__name']
    ordering = ['-created_at']
    readonly_fields = ['created_at']

    fieldsets = (
        (None, {
            'fields': ('product', 'customer_name', 'customer_phone', 'size', 'quantity', 'delivery_type', 'delivery_date', 'delivery_address', 'customer_note', 'is_confirmed')
        }),
        ('Vaqt ma\'lumotlari', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
