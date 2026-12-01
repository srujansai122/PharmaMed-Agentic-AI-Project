from django.http import JsonResponse
from django.shortcuts import redirect, render
from .forms import CreateUserForm,LoginForm
from django.contrib.auth import authenticate,login,logout

# Create your views here.
def register(request):
    form=CreateUserForm()
    if request.method=='POST':
        form=CreateUserForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')      
    return render(request,'users/register.html',{'form':form})


def user_login(request):
    form=LoginForm()
    if request.method=='POST':
        form=LoginForm(request,data=request.POST)
        if form.is_valid():
            username=request.POST.get('username')
            password=request.POST.get('password')
            user= authenticate(request,username=username,password=password)
            if user is not None:
                login(request,user)
                return redirect('index')    
    return render(request,'users/login.html',{'form':form})


def user_logout(request):
    logout(request)
    return redirect('login')
