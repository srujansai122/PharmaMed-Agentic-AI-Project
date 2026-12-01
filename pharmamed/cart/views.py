from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from .cart import Cart
from myapp.models import Product

def cart_add(request):
    if request.method == 'POST':
        cart = Cart(request)

        prod_id = request.POST.get('product_id')
        prod_quant = int(request.POST.get('product_quantity', 1))

        product = get_object_or_404(Product, id=prod_id)

        cart.add(product, prod_quant)

        return JsonResponse({
            'qty': len(cart)
        })

    return JsonResponse({'error': 'Invalid request'}, status=400)


def cart_overview(request):
    cart=Cart(request)
    return render(request,'cart/cart_overview.html',{'cart':cart})


def cart_delete(request):
    product_id = request.POST.get('product_id')

    if not product_id:
        return JsonResponse({
            'success': False,
            'message': 'Product ID is missing'
        }, status=400)

    cart = Cart(request)
    cart.delete(product_id)

    return JsonResponse({
        'success': True,
        'message': 'Product deleted successfully'
    })
    
def cart_update(request):
    product_id = request.POST.get('product_id')
    qty = request.POST.get('qty')

    try:
        product = Product.objects.get(id=product_id)
        qty = int(qty)
            
        cart = Cart(request)
        cart.add(product, qty)

        return JsonResponse({
            'success': True,
            'message': 'Quantity updated successfully'
        })

    except (Product.DoesNotExist, ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid product or quantity'
        }, status=400)
