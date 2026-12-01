import json
from django.contrib import messages
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from support.event_q import subscribe,unsubscribe,publish,subscribers
from orders.models import Order
from support.models import Complaint
from support.agents import run_support_agent
from support.models import Conversation, Message
from django.contrib.admin.views.decorators import staff_member_required

# Create your views here.

def chat(request,order_id):
      if request.method=='POST':
        data=json.loads(request.body)
        user_message=data.get('message')
        if not user_message:
            return JsonResponse({'error':'Empty message'},status=400)
        
        order=get_object_or_404(Order,id=order_id,user=request.user)
        products = ", ".join(item.product.name for item in order.items.all())
        
        conversation,created=Conversation.objects.get_or_create(order=order,user=request.user)
        
        Message.objects.create(conversation=conversation,role='user',content=user_message)
        
        agent_reply =run_support_agent(user_message,conversation.id,order.id,request.user.id)
        
        Message.objects.create(conversation=conversation,role='assistant',content=agent_reply)
        return JsonResponse({'reply': agent_reply })
    

@staff_member_required
def dashboard(request):
    conversations=Conversation.objects.all().order_by('-created_at')
    context={
        'conversations':conversations
    }
    return render(request,'support/dashboard.html',context)


@staff_member_required
def conversation_detail(request,conversation_id):
    conversation=get_object_or_404(Conversation,id=conversation_id)
    messages=conversation.messages.order_by('created_at')
    agentlogs=conversation.agentlogs.order_by('created_at')
    print(conversation)
    print(messages)
    print(agentlogs)
    context={
        'conversation':conversation,
        'messages':messages,
        'agentlogs':agentlogs
    }
    
    return render(request,'support/conversation_detail.html',context)

@staff_member_required
def conversation_stream(request,conversation_id):
    def event_stream(conversation_id):
        q=subscribe(conversation_id=conversation_id)
        try:
            while True:
                event=q.get()
                yield f"data: {json.dumps(event)}\n\n"
        finally:
            unsubscribe(conversation_id,q)
            
    return StreamingHttpResponse(event_stream(conversation_id),content_type='text/event-stream')
    



@staff_member_required
def complaints_list(request):

    complaints = Complaint.objects.select_related(
        'user', 'order', 'conversation'
    ).order_by('-created_at')

    context = {
        'complaints': complaints,
        'status_choices': Complaint.STATUS_CHOICES,
    }
    return render(request, 'support/complaints.html', context)


@staff_member_required
def update_complaint_status(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id)

    new_status = request.POST.get('status')

    if new_status not in dict(Complaint.STATUS_CHOICES):
        messages.error(request, "Invalid complaint status.")
        return redirect('complaints')

    complaint.status = new_status
    complaint.save(update_fields=['status'])

    messages.success(
        request,
        f"Complaint #{complaint.id} status updated successfully."
    )

    return redirect('complaints')
    