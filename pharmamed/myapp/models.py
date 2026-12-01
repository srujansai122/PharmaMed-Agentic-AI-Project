from django.db import models
from django.utils.text import slugify

class Product(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category=models.CharField(max_length=100)
    image=models.ImageField(upload_to='images/')
    in_stock = models.BooleanField(default=True)
    slug= models.SlugField(max_length=100,unique=True,blank=True)
    stock= models.IntegerField()
    active=models.BooleanField()
    
    def save(self,*args,**kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args,**kwargs)
    
    def __str__(self):
        return self.name
