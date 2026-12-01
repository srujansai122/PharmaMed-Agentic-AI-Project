from django.shortcuts import render,redirect,get_object_or_404
from cart.cart import Cart
from .models import Address, Order, OrderItem,RefundRequest
from .forms import AddressForm,RefundRequestForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from support.models import Complaint, Conversation,Message
# Create your views here.
def add_address(request):
    try:
        address=Address.objects.get(user=request.user)
    except Address.DoesNotExist:
        address=None
    if request.method=='POST':
        form =AddressForm(request.POST)
        if form.is_valid():
            address=form.save(commit=False)
            address.user=request.user
            address.save()
            return redirect('index')
    form =AddressForm(instance=address)
    return render(request,'orders/add_address.html',{'form':form})



@login_required
def request_refund(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if order.status != 'delivered':
        messages.error(request, "Refund can only be requested for delivered orders.")
        return redirect('order-detail', order_id=order.id)

    if not order.is_paid:
        messages.error(request, "Refund is available only for paid orders.")
        return redirect('order-detail', order_id=order.id)

    if order.refund_request.filter(status='pending').exists():
        messages.warning(request, "You already have a pending refund request.")
        return redirect('order-detail', order_id=order.id)

    if request.method == 'POST':

        form = RefundRequestForm(request.POST)

        if form.is_valid():

            refund = form.save(commit=False)
            refund.order = order
            refund.user = request.user
            refund.save()

            messages.success(request, "Your refund request has been submitted successfully.")

            return redirect('order-detail', order_id=order.id)

    else:
        form = RefundRequestForm()

    return render(request, 'orders/refund_request.html', {
        'form': form,
        'order': order
    })



def place_order(request):
    cart=Cart(request)
    order_success=False
    total_amount=cart.get_total_price()
    if request.user.is_authenticated:
        address = Address.objects.filter(user=request.user).first()
        order=Order.objects.create(user=request.user,amount=total_amount)
        order.delivery = (
        address.full_name + ", " +
        address.phone + ", " +
        address.hno + ", " +
        address.city + ", " +
        address.state + ", " +
        address.postal_code + ", " +
        address.country
        )
        order.save()
        for item in cart:
            OrderItem.objects.create(order=order,product=item['product'],quantity=item['qty'])
        order_success=True
        if order_success:
            return redirect('success')        
    else:
        order=Order.objects.create(amount=total_amount)
        for item in cart:
            OrderItem.objects.create(order=order,product=item['product'],quantity=item['qty'])
    return JsonResponse({'success':order_success})     


def success(request):
    return render(request,'orders/success-page.html')


@login_required
def orders_list(request):
    orders=Order.objects.filter(user=request.user)
    address = Address.objects.filter(user=request.user).first()
    context={
        'orders':orders,
        'address':address
    }
    return render(request, 'orders/orders.html',context=context)

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    address = Address.objects.filter(user=request.user).first()
    products = order.items.select_related('product').all()
    
    complaints = Complaint.objects.filter(
    order=order).order_by('-created_at')

    refunds = order.refund_request.all()
    
    try:
        conversation=Conversation.objects.get(order=order,user=request.user)
        previous_messages=conversation.messages.order_by('created_at')
    except Conversation.DoesNotExist:
        conversation=None
        previous_messages=[]
        
    
    context = {
        'order': order,
        'conversation':conversation,
        'previous_messages':previous_messages,
        'address': address,
        'products': products,
        'refunds': refunds,
        'complaints':complaints
    }

    return render(request, 'orders/order_detail.html', context)