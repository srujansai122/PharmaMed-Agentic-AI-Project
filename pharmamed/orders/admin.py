from django.contrib import admin
from .models import Address, Order,OrderItem,RefundRequest


# Register your models here.
admin.site.register(Address)
admin.site.register(Order)
admin.site.register(RefundRequest)
admin.site.register(OrderItem)
