from django.shortcuts import render, redirect
from django.db import models
from .models import Userprofile, Stock, Feedstock, Request
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.views import generic
from .forms import UserCreation

# Create your views views here.
# To handle sign up of salesagernt user and the manager user 
def signup(request):
    if request.method == 'POST':
        # creating access to our form(forms.py)
        form_data = UserCreation(request.POST)
        if form_data.is_valid():
            form_data.save()
            #to check if the data posted from the UserCreation from is valid
            username = form_data.cleaned_data.get('username')
            email = form_data.cleaned_data.get('email')
            #no after successfully registering, you are directed to the login form.
            # Optionally, redirect after successful signup
            return redirect('login')  # Assuming you have a 'login' url name
    else:
        form_data = UserCreation()
    return render(request, 'signup.html', {'form_data': form_data})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            form = AuthenticationForm()
            return render(request, 'login.html', {'form': form, 'title': 'login', 'error': 'Username and password are required'})
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
          # hasattr() is a built-in Python function used to check whether an object has a specific attribute.
            if hasattr(user, 'is_salesagent') and user.is_salesagent == True:
                auth_login(request, user)
                return redirect('/salesagent')
            elif hasattr(user, 'is_manager') and user.is_manager == True:
                auth_login(request, user)
                return redirect('/manager')
            else:
                auth_login(request, user)
                return redirect('/')
        else:
            form = AuthenticationForm()
            return render(request, 'login.html', {'form': form, 'title': 'login', 'error': 'Invalid credentials'})
    
    # This is the missing part - return response for GET requests
    form = AuthenticationForm()
    return render(request, 'login.html', {'form': form, 'title': 'login'})

def menu(request):
    # Fetch dashboard statistics
    total_chicks = Stock.objects.aggregate(total=models.Sum('quantity'))['total'] or 0
    total_users = Userprofile.objects.count()
    total_requests = Request.objects.count()
    total_feeds = Feedstock.objects.aggregate(total=models.Sum('quantity'))['total'] or 0
    
    # Fetch recent pending requests
    recent_requests = Request.objects.filter(status='Pending').order_by('-date')[:5]
    
    # Fetch pending payments (assuming we have a payment model or similar)
    # For now, we'll use dummy data as in the original template
    pending_payments = [
        {'due_date': '05-25-2025', 'farmer': 'Elijah ', 'amount': 'UGX 130,000'},
        {'due_date': '05-25-2025', 'farmer': 'Elijah Scott', 'amount': 'UGX 130,000'},
        {'due_date': '05-25-2025', 'farmer': 'Elijah Scott', 'amount': 'UGX 130,000'},
    ]
    
    context = {
        'total_chicks': f"{total_chicks:,}",
        'total_users': f"{total_users:,}",
        'total_requests': f"{total_requests:,}",
        'total_feeds': f"{total_feeds:,}",
        'recent_requests': recent_requests,
        'pending_payments': pending_payments,
    }
    
    return render(request, 'menu.html', context)

def home(request):
    return render(request, 'home.html')

def manager_bashboard(request):
    return render(request, 'Manager_bashboard.html')

def request(request):
    return render(request, 'request.html')

def payments(request):
    return render(request, 'payments.html')