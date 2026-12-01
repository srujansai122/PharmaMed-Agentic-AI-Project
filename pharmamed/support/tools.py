from datetime import timedelta
from django.utils import timezone
from orders.models import RefundRequest
from orders.models import Order,Address
from support.models import Complaint, Conversation
from .tracking_data import DELIVERY_DATA
from django.shortcuts import get_object_or_404

def get_order_details(order_id):
    try:
        order=Order.objects.get(id=order_id)
        products = ", ".join(
        f"Name: {item.product.name}, "
        f"Price: {item.product.price}, "
        f"Description: {item.product.description}"
        for item in order.items.select_related('product').all()
        )
        return {
            "order_id": order.id,
            'products':products,
            "amount": str(order.amount),
            "status": order.status,
            "carrier": order.carrier,
            "tracking_number": order.tracking_number,
            "delivery_address": order.delivery,
            'is_paid':order.is_paid,
            "ordered_on": order.created_at.strftime("%d %b %Y %H:%M:%S"),
            "days_since_order": (timezone.now() - order.created_at).days
        }
    except Order.DoesNotExist:
        return {"error": f"Order {order_id} not found"}


def get_refund_history(user_id):
    refunds = RefundRequest.objects.filter(
        user_id=user_id
    ).order_by('-created_at')
    products = []
    for refund in refunds:
        for item in refund.order.items.select_related('product').all():
            products.append(item.product.name)

    products = ", ".join(products)
    history=[]
    for refund in refunds:
        history.append({
            'order_id': refund.order.id,
            'products':products,
            'reason': refund.reason,
            'status':refund.status,
            'requested_on':refund.created_at.strftime("%d %b %Y"),
        })
    return {
        "total_refund_requests":len(history),
        'history':history
    }

def check_delivery_status(tracking_number,carrier):
    default_response= {
        "status": "Unknown",
        "last_location": "Trcaking info unavailable",
        "last_update": "N/A",
        "estimated_delivery": "Contact carrier directly",
        "delay_reason": "No updates from carrier",
    }
    result=DELIVERY_DATA.get(tracking_number,default_response)
    result["tracking_number"]=tracking_number
    result["carrier"]=carrier
    return result


def get_customer_risk_profile(user_id):
    refunds = RefundRequest.objects.filter(user_id=user_id)
    orders = Order.objects.filter(user_id=user_id)

    # recent 90 days refund requests
    recent_refunds = refunds.filter(created_at__gte=timezone.now() - timedelta(days=90)).count()

    denied = refunds.filter(status="denied").count()
    approved = refunds.filter(status="approved").count()
    pending = refunds.filter(status="pending").count()

    total_orders = orders.count()
    total_refunds = refunds.count()

    if total_orders > 0:
        refund_to_order_ratio = round(total_refunds / total_orders, 2)
    else:
        refund_to_order_ratio = 0
    
    return {
        "user_id": user_id,
        "total_orders": total_orders,
        "total_refund_requests": total_refunds,
        "refunds_last_90_days": recent_refunds,
        "denied_refunds": denied,
        "approved_refunds": approved,
        "pending_refunds": pending,
        "refund_to_order_ratio": refund_to_order_ratio
    }
    
    
    
def create_complaint(
    user_id,
    conversation_id,
    order_id,
    title,
    description,
    severity
):

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user_id=user_id,
        order_id=order_id
    )

    order = get_object_or_404(
        Order,
        id=order_id,
        user_id=user_id
    )

    complaint = Complaint.objects.create(
        user_id=user_id,
        conversation=conversation,
        order=order,
        title=title,
        description=description,
        severity=severity,
        status="OPEN"
    )

    return {
        "success": True,
        "complaint_id": complaint.id,
        "title": complaint.title,
        "severity": complaint.severity,
        "status": complaint.status,
        "message": "Complaint registered successfully"
    }


def get_complaints(user):

    complaints = Complaint.objects.filter(
        user=user
    ).order_by('-created_at')

    return [
        {
            "id": c.id,
            "order_id": c.order_id,
            "title": c.title,
            "description": c.description,
            "status": c.status,
            "severity": c.severity,
            "created_at": c.created_at.strftime("%d %b %Y")
        }
        for c in complaints
    ]