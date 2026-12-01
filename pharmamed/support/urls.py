from django.urls import path
from . import views
urlpatterns = [
    path('chat/<int:order_id>/',views.chat,name='chat'),
    path('dashboard/',views.dashboard,name='dashboard'),
    path('dashboard/<int:conversation_id>/',views.conversation_detail,name='conversation_detail'),
    
    path('dashboard/stream/<int:conversation_id>/',views.conversation_stream,name='conversation_stream'),
    
    path('complaints/', views.complaints_list, name='complaints'),
    path('complaints/<int:complaint_id>/update',views.update_complaint_status, name='update_complaint_status'),
]
