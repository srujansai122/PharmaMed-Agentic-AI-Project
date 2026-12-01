from decimal import Decimal
from myapp.models import Product


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = request.session.get('cart')

        if 'cart' not in request.session:
            cart = self.session['cart'] = {}
        self.cart = cart

    def __len__(self):
        return sum(int(item['qty']) for item in self.cart.values())

    def add(self, product, product_qty):
        product_id = str(product.id)
        product_qty = int(product_qty)

        if product_id in self.cart:
            self.cart[product_id]['qty'] = product_qty
        else:
            self.cart[product_id] = {
                'price': str(product.price),
                'qty': product_qty
            }

        self.session.modified = True
        
    def __iter__(self):
        product_ids=self.cart.keys()
        products=Product.objects.filter(id__in=product_ids)
        cart=self.cart.copy()
        for prod in products:
            cart[str(prod.id)]['product']=prod
        for item in cart.values():
            item['price']=Decimal(item['price'])
            item['total']=item['price']*int(item['qty'])
            yield item    
            
    def get_total_price(self):
        return sum(Decimal(item['price'])*Decimal(item['qty']) for item in self.cart.values())
    
    def delete(self,prod_id):
        prod_id=str(prod_id)
        if prod_id in self.cart:
            del self.cart[prod_id]
            
        self.session.modified=True
        