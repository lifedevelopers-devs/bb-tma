from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/products/', views.api_products, name='api_products'),
    path('api/orders/create/', views.api_order_create, name='api_order_create'),
    path('api/orders/<int:order_id>/confirm/', views.api_order_confirm, name='api_order_confirm'),
]
