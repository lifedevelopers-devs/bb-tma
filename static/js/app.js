// Initialize Telegram WebApp
const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

// State
let products = [];
let selectedProduct = null;
let selectedDeliveryType = null;

// Fetch products on load
document.addEventListener('DOMContentLoaded', fetchProducts);

async function fetchProducts() {
    try {
        const response = await fetch('/api/products/');
        const data = await response.json();
        products = data.products;
        renderProducts();
    } catch (error) {
        console.error('Mahsulotlarni yuklashda xatolik:', error);
        document.getElementById('products').innerHTML = '<div class="error">Xatolik yuz berdi. Qaytadan urinib ko\'ring.</div>';
    }
}

function renderProducts() {
    const container = document.getElementById('products');
    
    if (products.length === 0) {
        container.innerHTML = '<div class="loading">Mahsulotlar topilmadi</div>';
        return;
    }

    container.innerHTML = products.map(product => `
        <div class="product-card ${product.is_sold ? 'sold' : ''}" onclick="openOrderModal(${product.id})">
            <img src="${product.image || '/static/img/placeholder.png'}" alt="${product.name}" class="product-image" onerror="this.src='/static/img/placeholder.png'">
            <div class="product-info">
                <div class="product-name">${product.name}</div>
                <div class="product-price">${product.price} so'm</div>
                <div class="product-stock">Qoldiq: ${product.stock} ta</div>
                ${product.is_sold ? '<div class="sold-badge">SOTILDI</div>' : ''}
            </div>
        </div>
    `).join('');
}

function openOrderModal(productId) {
    selectedProduct = products.find(p => p.id === productId);
    
    if (!selectedProduct) {
        alert('Mahsulot topilmadi');
        return;
    }

    if (selectedProduct.is_sold) {
        alert('Bu mahsulot allaqachon sotilgan');
        return;
    }

    const sizes = selectedProduct.sizes.split(',').map(s => s.trim());
    
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = `
        <div id="message"></div>
        
        <div class="form-group">
            <label>Mahsulot</label>
            <div style="padding: 12px; background: var(--tg-theme-secondary-bg-color, #f5f5f5); border-radius: 8px;">
                <strong>${selectedProduct.name}</strong><br>
                Narxi: ${selectedProduct.price} so'm
            </div>
        </div>

        <div class="form-group">
            <label for="customer_name">Ismingiz *</label>
            <input type="text" id="customer_name" placeholder="Ismingizni kiriting" required>
        </div>

        <div class="form-group">
            <label for="customer_phone">Telefon raqamingiz *</label>
            <input type="tel" id="customer_phone" placeholder="+998 90 123 45 67" required>
        </div>

        <div class="form-group">
            <label for="size">Razmer *</label>
            <select id="size" required>
                ${sizes.map(size => `<option value="${size}">${size}</option>`).join('')}
            </select>
        </div>

        <div class="form-group">
            <label>Yetkazib berish turi *</label>
            <div class="delivery-options">
                <div class="delivery-option" onclick="selectDelivery('delivery')" id="delivery-option">
                    🚚 Yetkazib berish
                </div>
                <div class="delivery-option" onclick="selectDelivery('pickup')" id="pickup-option">
                    🏪 Olib ketish
                </div>
            </div>
        </div>

        <div class="form-group date-input" id="date-input-group">
            <label for="delivery_date">Kun va soat *</label>
            <input type="text" id="delivery_date" placeholder="Masalan: 27.12.2026 15:00">
        </div>

        <button class="btn" onclick="submitOrder()" id="submit-btn">Buyurtma berish</button>
    `;

    document.getElementById('modal').classList.add('active');
    selectedDeliveryType = null;
}

function selectDelivery(type) {
    selectedDeliveryType = type;
    
    document.getElementById('delivery-option').classList.remove('selected');
    document.getElementById('pickup-option').classList.remove('selected');
    document.getElementById(`${type}-option`).classList.add('selected');

    const dateInputGroup = document.getElementById('date-input-group');
    if (type === 'delivery') {
        dateInputGroup.classList.add('active');
    } else {
        dateInputGroup.classList.remove('active');
    }
}

async function submitOrder() {
    const customerName = document.getElementById('customer_name').value.trim();
    const customerPhone = document.getElementById('customer_phone').value.trim();
    const size = document.getElementById('size').value;
    const deliveryDate = document.getElementById('delivery_date').value.trim();
    const messageDiv = document.getElementById('message');
    const submitBtn = document.getElementById('submit-btn');

    if (!customerName || !customerPhone || !selectedDeliveryType) {
        messageDiv.innerHTML = '<div class="error">Barcha maydonlarni to\'ldiring</div>';
        return;
    }

    if (selectedDeliveryType === 'delivery' && !deliveryDate) {
        messageDiv.innerHTML = '<div class="error">Yetkazib berish kunini va vaqtini kiriting</div>';
        return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Yuborilmoqda...';

    const formData = new FormData();
    formData.append('product_id', selectedProduct.id);
    formData.append('customer_name', customerName);
    formData.append('customer_phone', customerPhone);
    formData.append('size', size);
    formData.append('delivery_type', selectedDeliveryType);
    formData.append('delivery_date', deliveryDate);

    try {
        const response = await fetch('/api/orders/create/', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            messageDiv.innerHTML = '<div class="success">Buyurtmangiz qabul qilindi! Tez orada siz bilan bog\'lanamiz.</div>';
            submitBtn.textContent = 'Yuborildi ✅';
            
            // Haptic feedback
            if (tg.HapticFeedback) {
                tg.HapticFeedback.notificationOccurred('success');
            }

            // Close modal after 2 seconds
            setTimeout(() => {
                closeModal();
                fetchProducts(); // Refresh products
            }, 2000);
        } else {
            messageDiv.innerHTML = `<div class="error">Xatolik: ${data.error || 'Noma\'lum xatolik'}</div>`;
            submitBtn.disabled = false;
            submitBtn.textContent = 'Qaytadan urinib ko\'ring';
        }
    } catch (error) {
        console.error('Buyurtma yuborishda xatolik:', error);
        messageDiv.innerHTML = '<div class="error">Xatolik yuz berdi. Internet aloqasini tekshiring.</div>';
        submitBtn.disabled = false;
        submitBtn.textContent = 'Qaytadan urinib ko\'ring';
    }
}

function closeModal() {
    document.getElementById('modal').classList.remove('active');
    selectedProduct = null;
    selectedDeliveryType = null;
}

// Close modal on backdrop click
document.getElementById('modal').addEventListener('click', (e) => {
    if (e.target.id === 'modal') {
        closeModal();
    }
});

// Close modal on ESC key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeModal();
    }
});
