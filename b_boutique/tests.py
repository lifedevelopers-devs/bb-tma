import json
from django.test import TestCase

from .models import Order, Product


class ProductApiTests(TestCase):
    def test_product_without_image_returns_null(self):
        Product.objects.create(name='Ko‘ylak', price='120000')

        response = self.client.get('/api/products/')

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['products'][0]['image'])


class OrderApiTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name='Ko‘ylak', price='120000', stock=4)
        self.second_product = Product.objects.create(
            name='Shim', price='230000', sizes='S, M', stock=2,
        )
        self.payload = {
            'items': [
                {'product_id': self.product.id, 'size': 'M', 'quantity': 2},
                {'product_id': self.second_product.id, 'size': 'S', 'quantity': 1},
            ],
            'customer': {'name': 'Ali Valiyev', 'phone': '+998 90 123 45 67'},
            'note': 'Eshik oldiga qo‘ng‘iroq qiling',
            'delivery': {
                'type': 'delivery',
                'address': 'Toshkent, Chilonzor 1',
                'date': '2026-12-30',
                'time': '14:30',
            },
        }

    def test_checkout_creates_cart_items_with_checkout_details(self):
        response = self.client.post(
            '/api/orders/create/',
            data=json.dumps(self.payload),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        order = Order.objects.get(product=self.product)
        self.assertEqual(order.quantity, 2)
        self.assertEqual(order.delivery_date, '2026-12-30 14:30')
        self.assertEqual(order.delivery_address, 'Toshkent, Chilonzor 1')
        self.assertEqual(order.customer_note, 'Eshik oldiga qo‘ng‘iroq qiling')
        self.assertEqual(Order.objects.count(), 2)

    def test_checkout_rejects_cart_exceeding_stock_without_partial_orders(self):
        self.payload['items'] = [
            {'product_id': self.product.id, 'size': 'M', 'quantity': 3},
            {'product_id': self.product.id, 'size': 'L', 'quantity': 2},
        ]

        response = self.client.post(
            '/api/orders/create/',
            data=json.dumps(self.payload),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
