import os
import json
import re
import requests
from datetime import datetime
from django.db import transaction
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Product, Order


BOT_TOKEN = os.environ.get('BOT_TOKEN')
GROUP_CHAT_ID = os.environ.get('GROUP_CHAT_ID')


def index(request):
    return render(request, 'index.html')


@require_http_methods(['GET'])
def api_products(request):
    products = Product.objects.all().order_by('-created_at')
    data = []
    for product in products:
        image_url = None
        if product.image and product.image.name:
            try:
                image_url = product.image.url
            except ValueError:
                image_url = None
        data.append({
            'id': product.id,
            'name': product.name,
            'price': str(product.price),
            'sizes': product.sizes,
            'image': image_url,
            'stock': product.stock,
            'is_sold': product.is_sold,
            'created_at': product.created_at.isoformat(),
        })
    return JsonResponse({'products': data})


@csrf_exempt
@require_http_methods(['POST'])
def api_order_create(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
        customer = data.get('customer') or {}
        delivery = data.get('delivery') or {}
        customer_name = customer.get('name', '').strip()
        customer_phone = customer.get('phone', '').strip()
        delivery_type = delivery.get('type')
        delivery_date = f"{delivery.get('date', '').strip()} {delivery.get('time', '').strip()}".strip()
        delivery_address = delivery.get('address', '').strip()
        customer_note = data.get('note', '').strip()
        items = data.get('items')

        if len(customer_name) < 2:
            return JsonResponse({'success': False, 'error': 'Ismingizni kiriting'}, status=400)
        if not re.fullmatch(r'\+998 \d{2} \d{3} \d{2} \d{2}', customer_phone):
            return JsonResponse({'success': False, 'error': 'Telefon raqam formati noto‘g‘ri'}, status=400)
        if delivery_type not in {'delivery', 'pickup'}:
            return JsonResponse({'success': False, 'error': 'Qabul qilish usulini tanlang'}, status=400)
        if not delivery.get('date') or not delivery.get('time'):
            return JsonResponse({'success': False, 'error': 'Kun va vaqtni tanlang'}, status=400)
        if delivery_type == 'delivery' and len(delivery_address) < 5:
            return JsonResponse({'success': False, 'error': 'Yetkazib berish manzilini kiriting'}, status=400)
        if not isinstance(items, list) or not items:
            return JsonResponse({'success': False, 'error': 'Savat bo‘sh'}, status=400)

        try:
            datetime.strptime(delivery_date, '%Y-%m-%d %H:%M')
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Kun yoki vaqt formati noto‘g‘ri'}, status=400)

        validated_items = []
        requested_quantities = {}
        with transaction.atomic():
            for item in items:
                try:
                    product_id = int(item.get('product_id'))
                    quantity = int(item.get('quantity'))
                except (TypeError, ValueError, AttributeError):
                    return JsonResponse({'success': False, 'error': 'Savatdagi mahsulot ma’lumoti noto‘g‘ri'}, status=400)
                size = str(item.get('size', '')).strip()
                try:
                    product = Product.objects.select_for_update().get(id=product_id)
                except Product.DoesNotExist:
                    return JsonResponse({'success': False, 'error': 'Mahsulot topilmadi'}, status=404)
                valid_sizes = [value.strip() for value in product.sizes.split(',') if value.strip()]
                requested_quantities[product_id] = requested_quantities.get(product_id, 0) + quantity
                if quantity < 1 or requested_quantities[product_id] > product.stock:
                    return JsonResponse({'success': False, 'error': f'{product.name}: mavjud qoldiq {product.stock} ta'}, status=400)
                if size not in valid_sizes:
                    return JsonResponse({'success': False, 'error': f'{product.name}: razmer tanlovi noto‘g‘ri'}, status=400)
                validated_items.append((product, size, quantity))
            created_orders = [
                Order.objects.create(
                    product=product,
                    customer_name=customer_name,
                    customer_phone=customer_phone,
                    size=size,
                    quantity=quantity,
                    delivery_type=delivery_type,
                    delivery_date=delivery_date,
                    delivery_address=delivery_address if delivery_type == 'delivery' else '',
                    customer_note=customer_note,
                )
                for product, size, quantity in validated_items
            ]

        for order in created_orders:
            send_telegram_receipt(order)
        return JsonResponse({'success': True, 'order_ids': [order.id for order in created_orders]})
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': 'So‘rov ma’lumoti noto‘g‘ri'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


def send_telegram_receipt(order):
    if not BOT_TOKEN or not GROUP_CHAT_ID:
        return

    delivery_text = "Yetkazib berish" if order.delivery_type == 'delivery' else "Olib ketish"
    if order.delivery_date:
        delivery_text += f"\n📅 {order.delivery_date}"

    message = f"""
🛒 *YANGI BUYURTMA*

👤 Mijoz: {order.customer_name}
📱 Telefon: {order.customer_phone}

👕 Mahsulot: {order.product.name}
💰 Narxi: {order.product.price} so'm
📏 Razmer: {order.size}
🔢 Soni: {order.quantity}

🚚 Yetkazib berish: {delivery_text}
📍 Manzil: {order.delivery_address or 'Olib ketish'}
📝 Izoh: {order.customer_note or 'Yo‘q'}

📦 Qoldiq: {order.product.stock} ta
🆔 Buyurtma ID: {order.id}
    """

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': GROUP_CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown',
        'reply_markup': {
            'inline_keyboard': [[
                {'text': '✅ Tasdiqlash', 'callback_data': f'confirm_order_{order.id}'}
            ]]
        }
    }

    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Telegram xabari yuborilmadi: {e}")


@csrf_exempt
@require_http_methods(['POST'])
def api_order_confirm(request, order_id):
    try:
        order = Order.objects.get(id=order_id)
        if order.is_confirmed:
            return JsonResponse({'success': False, 'error': 'Buyurtma allaqachon tasdiqlangan'})

        product = order.product
        if product.stock < order.quantity:
            return JsonResponse({'success': False, 'error': 'Omborda yetarli mahsulot qolmagan'}, status=400)
        product.stock -= order.quantity
        if product.stock == 0:
            product.is_sold = True
        product.save()

        order.is_confirmed = True
        order.save()

        return JsonResponse({'success': True})
    except Order.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Buyurtma topilmadi'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
