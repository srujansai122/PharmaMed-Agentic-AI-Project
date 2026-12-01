from django.db import models
from django.contrib.auth.models import User
from orders.models import Order

class Conversation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name="conversations")
    order=models.ForeignKey(Order, on_delete=models.CASCADE,related_name="conversations")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Conversation #{self.id} by {self.user.username} for Order {self.order.id} at {self.created_at}"
    
    @property
    def manager_involved(self):
        return self.agentlogs.filter(event_type='manager').exists()
    
    
    @property
    def risk_assessed(self):
        return self.agentlogs.filter(event_type='risk').exists()
    
class Message(models.Model):
    Role_Choices=[
        ('user','User'),
        ('assistant','Assistant'),
    ]
    conversation=models.ForeignKey(Conversation, on_delete=models.CASCADE,related_name="messages")
    role=models.CharField(max_length=20,choices=Role_Choices)
    content=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}"
    

class AgentLog(models.Model):
    EventChoices=[
        ('support','Support Agent'),
        ('tool_call','Tool call'),
        ('tool_result','Tool Result'),
        ('manager','Manager Agent'),
        ('risk','Risk Agent'),
        ('final','Final Reply'),
        ('complaint', 'Complaint Agent'),
    ]
    conversation=models.ForeignKey(Conversation, on_delete=models.CASCADE,related_name="agentlogs")
    event_type=models.CharField(max_length=20,choices=EventChoices)
    message=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"[{self.event_type}] -{self.message[:40]}"
    
    

class Complaint(models.Model):

    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
        ('REJECTED', 'Rejected'),
    ]

    SEVERITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="complaints"
    )

    title = models.CharField(max_length=200)
    description = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="OPEN"
    )

    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_CHOICES,
        default="LOW"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Complaint #{self.id} - {self.title}"
