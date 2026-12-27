import os
import requests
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
        data.append({
            'id': product.id,
            'name': product.name,
            'price': str(product.price),
            'sizes': product.sizes,
            'image': product.images.url if product.images else None,
            'stock': product.stock,
            'is_sold': product.is_sold,
            'created_at': product.created_at.isoformat(),
        })
    return JsonResponse({'products': data})


@csrf_exempt
@require_http_methods(['POST'])
def api_order_create(request):
    try:
        data = request.POST
        product_id = data.get('product_id')
        customer_name = data.get('customer_name')
        customer_phone = data.get('customer_phone')
        size = data.get('size')
        delivery_type = data.get('delivery_type')
        delivery_date = data.get('delivery_date', '')

        product = Product.objects.get(id=product_id)

        order = Order.objects.create(
            product=product,
            customer_name=customer_name,
            customer_phone=customer_phone,
            size=size,
            delivery_type=delivery_type,
            delivery_date=delivery_date,
        )

        send_telegram_receipt(order)

        return JsonResponse({'success': True, 'order_id': order.id})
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

🚚 Yetkazib berish: {delivery_text}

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
        if product.stock > 0:
            product.stock -= 1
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
