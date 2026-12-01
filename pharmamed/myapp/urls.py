from django.urls import path,include
from . import views

urlpatterns = [
    path('',views.index,name='index'),
    path("product/<slug:slug>",views.detail,name='product_detail')
]