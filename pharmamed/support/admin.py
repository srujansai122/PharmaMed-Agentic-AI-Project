from django.contrib import admin

# Register your models here.
from .models import Conversation,AgentLog,Message,Complaint

# Register your models here.
admin.site.register(Message)
admin.site.register(Conversation)
admin.site.register(AgentLog)
admin.site.register(Complaint)

