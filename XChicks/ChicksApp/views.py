from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from django.db.models import Sum, Count
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import ValidationError
from functools import wraps
from datetime import datetime

# Models and forms
from .models import *  # Userprofile, Stock, Feedstock, Farmer, Request, etc.
from .forms import UserCreation, FarmerRegistrationForm, RequestForm, StockForm

# Optional Task model support (if present in models)
try:
    from .models import Task  # noqa: F401
except Exception:  # pragma: no cover - handle when Task is not defined
    Task = None


# =====================
# Auth: Signup/Login/Logout
# =====================

def signup(request):
    if request.method == 'POST':
        form_data = UserCreation(request.POST)
        if form_data.is_valid():
            form_data.save()
            username = form_data.cleaned_data.get('username')
            email = form_data.cleaned_data.get('email')
            messages.success(request, 'Account created successfully!')
            return redirect('login')
    else:
        form_data = UserCreation()
    return render(request, 'signup.html', {'form_data': form_data})


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            if getattr(user, 'is_manager', False):
                return redirect('manager_dashboard')
            elif getattr(user, 'is_salesagent', False):
                return redirect('sales_dashboard')
            elif getattr(user, 'is_customer', False):
                return redirect('customer_dashboard')
            return redirect('home')
        messages.error(request, 'Invalid username or password.')
    form = AuthenticationForm()
    return render(request, 'login.html', {'form': form, 'title': 'login'})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


# =====================
# Navigation/Home
# =====================

def home(request):
    # Landing page with timeline for new users
    return render(request, 'Home.html')


def homepage(request):
    # Legacy index page
    return render(request, 'index.html')


def navigation_dashboard(request):
    return render(request, 'navigation_dashboard.html')


# =====================
# Role-based access helpers
# =====================

def role_required(flag_attr):
    """Require user to be authenticated and have a boolean flag on the user profile."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if getattr(request.user, flag_attr, False):
                return view_func(request, *args, **kwargs)
            messages.error(request, 'You are not authorized to access this page.')
            return redirect('navigation_dashboard')
        return _wrapped
    return decorator


def role_required_any(flag_attrs):
    """Allow access if the user has any of the provided boolean flags."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if any(getattr(request.user, f, False) for f in flag_attrs):
                return view_func(request, *args, **kwargs)
            messages.error(request, 'You are not authorized to access this page.')
            return redirect('navigation_dashboard')
        return _wrapped
    return decorator


# =====================
# Manager views
# =====================

@role_required('is_manager')
def manager_dashboard(request):
    total_requests = Request.objects.count()
    pending_requests = Request.objects.filter(status='Pending').count()
    approved_requests = Request.objects.filter(status='Approved').count()
    total_stock = Stock.objects.aggregate(total=models.Sum('quantity')).get('total') or 0
    recent_requests = Request.objects.select_related('farmer').order_by('-date')[:10]

    context = {
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
        'total_stock': total_stock,
        'recent_requests': recent_requests,
    }
    return render(request, 'Manager_bashboard.html', context)


@role_required('is_manager')
def manage_stock(request):
    stock_items = Stock.objects.all().order_by('-date_added')
    
    stock_stats = Stock.objects.aggregate(
        total_quantity=Sum('quantity'),
        broiler_count=Count('chick_type', filter=models.Q(chick_type='Broiler')),
        layer_count=Count('chick_type', filter=models.Q(chick_type='Layer'))
    )
    
    context = {
        'stock_items': stock_items,
        'stock_stats': stock_stats,
        'total_batches': stock_items.count(),
    }
    
    return render(request, 'manager/manage_stock.html', context)


@role_required('is_manager')
def add_stock(request):
    if request.method == 'POST':
        try:
            Stock.objects.create(
                batch_name=request.POST['batch_name'],
                quantity=int(request.POST['quantity']),
                chick_type=request.POST['chick_type'],
                chick_breed=request.POST['chick_breed'],
                price=int(request.POST['price']),
                chicks_age=int(request.POST['chicks_age']),
                registered_by=request.user
            )
            messages.success(request, 'Stock added successfully!')
            return redirect('manage_stock')
        except Exception as e:
            messages.error(request, f'Error adding stock: {str(e)}')
    
    return render(request, 'manager/stock_form.html', {'mode': 'add'})


@role_required('is_manager')
def edit_stock(request, price):
    try:
        stock = Stock.objects.get(price=price)
    except Stock.DoesNotExist:
        messages.error(request, 'Stock not found.')
        return redirect('manage_stock')
    
    if request.method == 'POST':
        try:
            stock.batch_name = request.POST['batch_name']
            stock.quantity = int(request.POST['quantity'])
            stock.chick_type = request.POST['chick_type']
            stock.chick_breed = request.POST['chick_breed']
            stock.chicks_age = int(request.POST['chicks_age'])
            stock.save()
            messages.success(request, 'Stock updated successfully!')
            return redirect('manage_stock')
        except Exception as e:
            messages.error(request, f'Error updating stock: {str(e)}')
    
    return render(request, 'manager/stock_form.html', {
        'mode': 'edit',
        'form_values': stock
    })


@role_required('is_manager')
def delete_stock(request, price):
    try:
        stock = Stock.objects.get(price=price)
        stock.delete()
        messages.success(request, 'Stock deleted successfully!')
    except Stock.DoesNotExist:
        messages.error(request, 'Stock not found.')
    except Exception as e:
        messages.error(request, f'Error deleting stock: {str(e)}')
    
    return redirect('manage_stock')


@role_required('is_manager')
def manage_requests(request):
    # Placeholder: redirect to dashboard until a dedicated template is provided
    messages.info(request, 'Use the dashboard to view recent requests. Approval is available via action links.')
    return redirect('manager_dashboard')


@role_required('is_manager')
def approve_request(request, request_id: int):
    req = get_object_or_404(Request, pk=request_id)
    if req.status != 'Pending':
        messages.warning(request, 'Only pending requests can be approved.')
        return redirect('manager_dashboard')

    req.status = 'Rejected'
    req.status = 'Approved'
    req.approved_by = request.user
    req.approved_date = timezone.now()
    req.save()

    messages.success(request, 'Request approved successfully.')
    return redirect('manager_dashboard')

@role_required('is_manager')
def reject_request(request, request_id: int):
    req = get_object_or_404(Request, pk=request_id)
    if req.status != 'Pending':
        messages.warning(request, 'Only pending requests can be rejected.')
        return redirect('manager_dashboard')

    req.status = 'Rejected'
    req.status = 'Approved'
    req.approved_by = request.user
    req.approved_date = timezone.now()
    req.save()

    messages.success(request, 'Request rejected successfully.')
    return redirect('manager_dashboard')

# =====================
# Sales views
# =====================

@role_required('is_salesagent')
def sales_dashboard(request):
    total_requests = Request.objects.count()
    approved_requests = Request.objects.filter(status='Approved').count()
    pending_requests = Request.objects.filter(status='Pending').count()
    recent_requests = Request.objects.select_related('farmer').order_by('-date')[:10]

    context = {
        'total_requests': total_requests,
        'approved_requests': approved_requests,
        'pending_requests': pending_requests,
        'recent_requests': recent_requests,
    }
    return render(request, 'sales/sales_dashboard.html', context)


@role_required_any(['is_salesagent', 'is_customer'])
def record_request(request):
    # Accept from sales or customer
    form_values = {}
    if request.method == 'POST':
        chick_type = request.POST.get('chick_type')
        chick_breed = request.POST.get('chick_breed')
        quantity = request.POST.get('quantity')
        feeds_needed = request.POST.get('feeds_needed', 'No')
        feeds_quantity = request.POST.get('feeds_quantity', '0')
        chicks_period = request.POST.get('chicks_period', '0')
        delivered = request.POST.get('delivered', 'No')

        form_values = {
            'chick_type': chick_type,
            'chick_breed': chick_breed,
            'quantity': quantity,
            'feeds_needed': feeds_needed,
            'feeds_quantity': feeds_quantity,
            'chicks_period': chicks_period,
            'delivered': delivered,
        }

        errors = []
        try:
            quantity_int = int(quantity)
            if quantity_int <= 0:
                errors.append('Quantity must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Quantity is required and must be a number.')

        try:
            chicks_period_int = int(chicks_period or 0)
            if chicks_period_int < 0:
                errors.append('Chicks age cannot be negative.')
        except (TypeError, ValueError):
            errors.append('Chicks age must be a number.')

        try:
            feeds_qty_int = int(feeds_quantity or 0)
        except (TypeError, ValueError):
            errors.append('Feeds quantity must be a number.')
            feeds_qty_int = 0

        if feeds_needed == 'Yes':
            if not (1 <= feeds_qty_int <= 2):
                errors.append('When feeds are needed, feeds quantity must be between 1 and 2 bags.')
        else:
            feeds_qty_int = 0

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            Request.objects.create(
                farmer=None,  # No farmer linked from this form
                chick_type=chick_type,
                chick_breed=chick_breed,
                quantity=quantity_int,
                feeds_needed=feeds_needed,
                feeds_quantity=feeds_qty_int,
                chicks_period=chicks_period_int,
                delivered=delivered,
            )
            messages.success(request, 'Request recorded successfully.')
            return redirect('sales_dashboard' if request.user.is_salesagent else 'navigation_dashboard')

    return render(request, 'sales/record_request.html', {'form_values': form_values})


# =====================
# Customer views
# =====================

@role_required('is_customer')
def customer_dashboard(request):
    # Placeholder: A dedicated customer dashboard template is not provided yet.
    messages.info(request, 'Customer dashboard is not yet implemented. Use Request Chicks to place requests.')
    return redirect('navigation_dashboard')

@login_required
def register_farmer(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        gender = request.POST.get('gender')
        nin = request.POST.get('nin')
        recommender_name = request.POST.get('recommender_name')
        recommender_nin = request.POST.get('recommender_nin')
        tel_number = request.POST.get('tel_number')
        dob_str = request.POST.get('dob')
        farmer_type = request.POST.get('farmer_type')

        # Basic validation
        if Farmer.objects.filter(nin=nin).exists():
            messages.error(request, 'A farmer with this NIN already exists.')
            return render(request, 'farmer.html')

        try:
            dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
        except Exception:
            messages.error(request, 'Invalid date of birth.')
            return render(request, 'farmer.html')

        temp_farmer = Farmer(
            fullname=fullname,
            gender=gender,
            nin=nin,
            recommender_name=recommender_name,
            recommender_nin=recommender_nin,
            tel_number=tel_number,
            dob=dob,
            farmer_type=farmer_type,
        )

        if not (20 <= temp_farmer.age <= 30):
            messages.error(request, 'Only youth aged 20–30 years are eligible.')
            return render(request, 'farmer.html')

        temp_farmer.save()
        messages.success(request, 'Farmer registered successfully.')
        return redirect('navigation_dashboard')

    return render(request, 'farmer.html')


@role_required('is_customer')
def request_chicks(request):
    if request.method == 'POST':
        chick_type = request.POST.get('chick_type')
        chick_breed = request.POST.get('chick_breed')
        quantity = request.POST.get('quantity')
        feeds_needed = request.POST.get('feeds_needed', 'No')
        feeds_quantity = request.POST.get('feeds_quantity', '0')
        chicks_period = request.POST.get('chicks_period', '0')

        errors = []
        try:
            quantity_int = int(quantity)
            if quantity_int <= 0:
                errors.append('Quantity must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Quantity is required and must be a number.')

        try:
            chicks_period_int = int(chicks_period or 0)
            if chicks_period_int < 0:
                errors.append('Chicks age cannot be negative.')
        except (TypeError, ValueError):
            errors.append('Chicks age must be a number.')

        try:
            feeds_qty_int = int(feeds_quantity or 0)
        except (TypeError, ValueError):
            errors.append('Feeds quantity must be a number.')
            feeds_qty_int = 0

        if feeds_needed == 'Yes':
            if not (1 <= feeds_qty_int <= 2):
                errors.append('When feeds are needed, feeds quantity must be between 1 and 2 bags.')
        else:
            feeds_qty_int = 0

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            Request.objects.create(
                farmer=None,  # No farmer link captured by this form for now
                chick_type=chick_type,
                chick_breed=chick_breed,
                quantity=quantity_int,
                feeds_needed=feeds_needed,
                feeds_quantity=feeds_qty_int,
                chicks_period=chicks_period_int,
            )
            messages.success(request, 'Your request has been submitted.')
            return redirect('navigation_dashboard')

    return render(request, 'request.html')


@login_required
def edit_request(request, request_id: int):
    req = get_object_or_404(Request, pk=request_id)
    if req.status != 'Pending':
        messages.error(request, 'Only pending requests can be edited.')
        return redirect('navigation_dashboard')

    if request.method == 'POST':
        chick_type = request.POST.get('chick_type')
        chick_breed = request.POST.get('chick_breed')
        quantity = request.POST.get('quantity')
        feeds_needed = request.POST.get('feeds_needed', 'No')
        feeds_quantity = request.POST.get('feeds_quantity', '0')
        chicks_period = request.POST.get('chicks_period', '0')

        errors = []
        try:
            req.quantity = int(quantity)
            if req.quantity <= 0:
                errors.append('Quantity must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Quantity is required and must be a number.')

        try:
            req.chicks_period = int(chicks_period or 0)
            if req.chicks_period < 0:
                errors.append('Chicks age cannot be negative.')
        except (TypeError, ValueError):
            errors.append('Chicks age must be a number.')

        try:
            feeds_qty_int = int(feeds_quantity or 0)
        except (TypeError, ValueError):
            errors.append('Feeds quantity must be a number.')
            feeds_qty_int = 0

        if feeds_needed == 'Yes':
            if not (1 <= feeds_qty_int <= 2):
                errors.append('When feeds are needed, feeds quantity must be between 1 and 2 bags.')
        else:
            feeds_qty_int = 0

        req.chick_type = chick_type
        req.chick_breed = chick_breed
        req.feeds_needed = feeds_needed
        req.feeds_quantity = feeds_qty_int

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            req.save()
            messages.success(request, 'Request updated successfully.')
            return redirect('navigation_dashboard')

    form_values = {
        'chick_type': req.chick_type,
        'chick_breed': req.chick_breed,
        'quantity': req.quantity,
        'feeds_needed': req.feeds_needed,
        'feeds_quantity': req.feeds_quantity,
        'chicks_period': req.chicks_period,
    }
    return render(request, 'sales/record_request.html', {'form_values': form_values})


@login_required
def delete_request(request, request_id: int):
    req = get_object_or_404(Request, pk=request_id)
    if req.status != 'Pending':
        messages.error(request, 'Only pending requests can be deleted.')
    else:
        req.delete()
        messages.success(request, 'Request deleted successfully.')

    # Redirect based on role
    if getattr(request.user, 'is_salesagent', False):
        return redirect('sales_dashboard')
    elif getattr(request.user, 'is_manager', False):
        return redirect('manager_dashboard')
    elif getattr(request.user, 'is_customer', False):
        return redirect('navigation_dashboard')
    return redirect('home')


# =====================
# Payment views
# =====================

@login_required
def payment_list(request):
    payments = Payment.objects.all()
    return render(request, 'payments/payment_list.html', {'payments': payments})


@login_required
def record_payment(request):
    if request.method == 'POST':
        payer_name = request.POST.get('payer_name')
        amount = request.POST.get('amount')
        payment_date = request.POST.get('payment_date')
        payment_method = request.POST.get('payment_method')
        
        errors = []
        
        if not payer_name:
            errors.append('Payer name is required.')
            
        try:
            amount_decimal = float(amount)
            if amount_decimal <= 0:
                errors.append('Amount must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Amount is required and must be a valid number.')
            
        if not payment_date:
            errors.append('Payment date is required.')
            
        if not payment_method:
            errors.append('Payment method is required.')
            
        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            Payment.objects.create(
                payer_name=payer_name,
                amount=amount_decimal,
                payment_date=payment_date,
                payment_method=payment_method,
                recorded_by=request.user
            )
            messages.success(request, 'Payment recorded successfully.')
            return redirect('payment_list')
    
    return render(request, 'payments/record_payment.html')


@login_required
def edit_payment(request, payment_id):
    payment = get_object_or_404(Payment, pk=payment_id)
    
    if request.method == 'POST':
        payment.payer_name = request.POST.get('payer_name')
        payment.amount = request.POST.get('amount')
        payment.payment_date = request.POST.get('payment_date')
        payment.payment_method = request.POST.get('payment_method')
        
        payment.save()
        messages.success(request, 'Payment updated successfully.')
        return redirect('payment_list')
    
    return render(request, 'payments/edit_payment.html', {'payment': payment})


@login_required
def delete_payment(request, payment_id):
    payment = get_object_or_404(Payment, pk=payment_id)
    payment.delete()
    messages.success(request, 'Payment deleted successfully.')
    return redirect('payment_list')


# =====================
# Reports views
# =====================

@login_required
def reports_dashboard(request):
    from django.db.models import Sum, Count, Avg
    from datetime import date, timedelta
    
    # Get date ranges
    today = date.today()
    last_30_days = today - timedelta(days=30)
    last_7_days = today - timedelta(days=7)
    
    # Payment analytics
    total_payments = Payment.objects.aggregate(
        total_amount=Sum('amount'),
        total_count=Count('id')
    )
    
    payments_last_30_days = Payment.objects.filter(
        payment_date__gte=last_30_days
    ).aggregate(
        total_amount=Sum('amount'),
        total_count=Count('id')
    )
    
    # Request analytics
    request_stats = {
        'total_requests': Request.objects.count(),
        'pending_requests': Request.objects.filter(status='Pending').count(),
        'approved_requests': Request.objects.filter(status='Approved').count(),
        'rejected_requests': Request.objects.filter(status='Rejected').count(),
    }
    
    # Stock analytics
    stock_stats = Stock.objects.aggregate(
        total_quantity=Sum('quantity'),
        broiler_count=Count('chick_type', filter=models.Q(chick_type='Broiler')),
        layer_count=Count('chick_type', filter=models.Q(chick_type='Layer'))
    )
    
    # Farmer analytics
    farmer_stats = {
        'total_farmers': Farmer.objects.count(),
        'male_farmers': Farmer.objects.filter(gender='Male').count(),
        'female_farmers': Farmer.objects.filter(gender='Female').count(),
        'starter_farmers': Farmer.objects.filter(farmer_type='Starter').count(),
        'returning_farmers': Farmer.objects.filter(farmer_type='Returning').count(),
    }
    
    # Recent activities
    recent_payments = Payment.objects.order_by('-date_recorded')[:5]
    recent_requests = Request.objects.select_related('farmer').order_by('-date')[:5]
    
    context = {
        'total_payments': total_payments,
        'payments_last_30_days': payments_last_30_days,
        'request_stats': request_stats,
        'stock_stats': stock_stats,
        'farmer_stats': farmer_stats,
        'recent_payments': recent_payments,
        'recent_requests': recent_requests,
    }
    
    return render(request, 'reports/reports_dashboard.html', context)


@login_required
def payment_reports(request):
    from django.db.models import Sum, Count
    from datetime import date, timedelta
    
    # Payment method breakdown
    payment_methods = Payment.objects.values('payment_method').annotate(
        total_amount=Sum('amount'),
        count=Count('id')
    ).order_by('-total_amount')
    
    # Monthly payment trends (last 6 months)
    today = date.today()
    monthly_payments = []
    for i in range(6):
        month_start = date(today.year, today.month - i, 1) if today.month > i else date(today.year - 1, 12 - (i - today.month), 1)
        if today.month > i:
            month_end = date(today.year, today.month - i + 1, 1) - timedelta(days=1) if today.month - i < 12 else date(today.year + 1, 1, 1) - timedelta(days=1)
        else:
            month_end = date(today.year, 1, 1) - timedelta(days=1) if i - today.month == 11 else date(today.year, today.month - i + 1, 1) - timedelta(days=1)
        
        monthly_total = Payment.objects.filter(
            payment_date__gte=month_start,
            payment_date__lte=month_end
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        monthly_payments.append({
            'month': month_start.strftime('%B %Y'),
            'total': monthly_total
        })
    
    monthly_payments.reverse()
    
    context = {
        'payment_methods': payment_methods,
        'monthly_payments': monthly_payments,
    }
    
    return render(request, 'reports/payment_reports.html', context)


@login_required
def stock_reports(request):
    from django.db.models import Sum, Count, Avg
    
    # Stock summary by type and breed
    stock_by_type = Stock.objects.values('chick_type').annotate(
        total_quantity=Sum('quantity'),
        batch_count=Count('chick_type'),
        avg_price=Avg('price')
    )
    
    stock_by_breed = Stock.objects.values('chick_breed').annotate(
        total_quantity=Sum('quantity'),
        batch_count=Count('chick_breed')
    )
    
    # Low stock alerts (assuming less than 100 is low)
    low_stock = Stock.objects.filter(quantity__lt=100)
    
    # Recent stock additions
    recent_stock = Stock.objects.order_by('-date_added')[:10]
    
    context = {
        'stock_by_type': stock_by_type,
        'stock_by_breed': stock_by_breed,
        'low_stock': low_stock,
        'recent_stock': recent_stock,
    }
    
    return render(request, 'reports/stock_reports.html', context)



