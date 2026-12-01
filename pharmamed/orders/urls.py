from django.urls import path,include
from . import views

urlpatterns = [
    path('/checkout',views.add_address,name='checkout'),
    path('/place-order',views.place_order,name='placeorder'),
    path('/success',views.success,name='success'),
    path("/my-orders",views.orders_list,name="orders_list"),
    path("/order-detail/<int:order_id>",views.order_detail,name="order-detail"),
    path('order/<int:order_id>/refund/',views.request_refund,name='request_refund'),
    
    
]