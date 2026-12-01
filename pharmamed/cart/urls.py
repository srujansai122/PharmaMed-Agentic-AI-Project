from django.urls import path,include
from . import views

urlpatterns = [
    path('',views.cart_add,name='cart_add'),
    path("/delete_item",views.cart_delete,name='cart-item-delete'),
    path("/update_item",views.cart_update,name="cart-item-update"),
    path('/cart-overview',views.cart_overview,name='cart-overview')
]