from django.db import models
from django.contrib.auth.models import User
from  myapp.models import Product

# Create your models here.
class Address(models.Model):
    user= models.ForeignKey(User,on_delete=models.CASCADE)
    full_name= models.CharField(max_length=20)
    phone= models.CharField(max_length=20)
    hno= models.CharField(max_length=50)
    city= models.CharField(max_length=20)
    state=models.CharField(max_length=20)
    postal_code= models.CharField(max_length=20)
    country=models.CharField(max_length=20)
    
    
    

class Order(models.Model):
    Choices=[
        ('pending','Pending'),
        ('dispatched','Dispatched'),
        ('delivered','Delivered'),
        ('cancelled','Cancelled')
    ]
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="orders")
    amount=models.DecimalField(max_digits=10,decimal_places=2,default=0)
    
    status=models.CharField(max_length=20,choices=Choices,default="pending")
    carrier=models.CharField(max_length=100,blank=True)
    tracking_number=models.CharField(max_length=100,blank=True)
    delivery=models.TextField(blank=True)
    is_paid= models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True,null=True)
    
    def __str__(self):
        products = ", ".join(item.product.name for item in self.items.all())
        return f"Order #{self.id} - {products} - {self.status}"
    
 


class RefundRequest(models.Model):
    Choices=[
            ('pending','Pending'),
            ('approved','Approved'),
            ('denied','Denied'),
        ]
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name="refund_request")
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="refund_request")
    reason=models.TextField()
    status=models.CharField(max_length=20,choices=Choices,default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Refund for order ${self.order.id} - {self.status}"


class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    quantity= models.PositiveIntegerField(default=1)
    
    @property
    def total_price(self):
        return self.product.price*self.quantity