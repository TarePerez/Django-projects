from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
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
    # Simple landing to the navigation dashboard
    return render(request, 'navigation_dashboard.html')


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
    stocks = Stock.objects.select_related('registered_by').order_by('-date_added')
    return render(request, 'manager/manage_stock.html', {'stocks': stocks})


@role_required('is_manager')
def add_stock(request):
    if request.method == 'POST':
        batch_name = request.POST.get('batch_name', '').strip()
        quantity = request.POST.get('quantity')
        chick_type = request.POST.get('chick_type')
        chick_breed = request.POST.get('chick_breed')
        price = request.POST.get('price')
        chicks_age = request.POST.get('chicks_age')

        errors = []
        if not batch_name:
            errors.append('Batch name is required.')
        if Stock.objects.filter(batch_name=batch_name).exists():
            errors.append('Batch name already exists.')

        try:
            quantity_int = int(quantity)
            if quantity_int <= 0:
                errors.append('Quantity must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Quantity must be a number.')
            quantity_int = 0

        if chick_type not in dict(Stock.CHICK_TYPE_CHOICES):
            errors.append('Invalid chick type.')
        if chick_breed not in dict(Stock.CHICK_BREED_CHOICES):
            errors.append('Invalid chick breed.')

        try:
            price_int = int(price)
            if price_int <= 0:
                errors.append('Price must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Price must be a number.')
            price_int = None

        try:
            age_int = int(chicks_age or 0)
            if age_int < 0:
                errors.append('Age cannot be negative.')
        except (TypeError, ValueError):
            errors.append('Age must be a number.')
            age_int = 0

        if price_int is not None and Stock.objects.filter(pk=price_int).exists():
            errors.append('A stock entry with the same price (primary key) already exists.')

        if errors:
            for e in errors:
                messages.error(request, e)
            # re-render form with previously entered values
            form_values = {
                'batch_name': batch_name,
                'quantity': quantity,
                'chick_type': chick_type,
                'chick_breed': chick_breed,
                'price': price,
                'chicks_age': chicks_age,
            }
            return render(request, 'manager/stock_form.html', {'form_values': form_values, 'mode': 'add'})

        Stock.objects.create(
            batch_name=batch_name,
            quantity=quantity_int,
            chick_type=chick_type,
            chick_breed=chick_breed,
            price=price_int,
            registered_by=request.user,
            chicks_age=age_int,
        )
        messages.success(request, 'Stock added successfully.')
        return redirect('manage_stock')

    return render(request, 'manager/stock_form.html', {'form_values': {}, 'mode': 'add'})


@role_required('is_manager')
def edit_stock(request, price: int):
    stock = get_object_or_404(Stock, pk=price)

    if request.method == 'POST':
        batch_name = request.POST.get('batch_name', '').strip()
        quantity = request.POST.get('quantity')
        chick_type = request.POST.get('chick_type')
        chick_breed = request.POST.get('chick_breed')
        chicks_age = request.POST.get('chicks_age')

        errors = []
        if not batch_name:
            errors.append('Batch name is required.')
        if Stock.objects.filter(batch_name=batch_name).exclude(pk=stock.pk).exists():
            errors.append('Batch name already exists.')

        try:
            quantity_int = int(quantity)
            if quantity_int <= 0:
                errors.append('Quantity must be greater than 0.')
        except (TypeError, ValueError):
            errors.append('Quantity must be a number.')
            quantity_int = stock.quantity

        if chick_type not in dict(Stock.CHICK_TYPE_CHOICES):
            errors.append('Invalid chick type.')
        if chick_breed not in dict(Stock.CHICK_BREED_CHOICES):
            errors.append('Invalid chick breed.')

        try:
            age_int = int(chicks_age or 0)
            if age_int < 0:
                errors.append('Age cannot be negative.')
        except (TypeError, ValueError):
            errors.append('Age must be a number.')
            age_int = stock.chicks_age

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            stock.batch_name = batch_name
            stock.quantity = quantity_int
            stock.chick_type = chick_type
            stock.chick_breed = chick_breed
            stock.chicks_age = age_int
            stock.save()
            messages.success(request, 'Stock updated successfully.')
            return redirect('manage_stock')

    form_values = {
        'batch_name': stock.batch_name,
        'quantity': stock.quantity,
        'chick_type': stock.chick_type,
        'chick_breed': stock.chick_breed,
        'price': stock.price,  # primary key (read-only in form)
        'chicks_age': stock.chicks_age,
    }
    return render(request, 'manager/stock_form.html', {'form_values': form_values, 'mode': 'edit'})


@role_required('is_manager')
def delete_stock(request, price: int):
    stock = get_object_or_404(Stock, pk=price)
    if request.method == 'POST':
        stock.delete()
        messages.success(request, 'Stock deleted successfully.')
        return redirect('manage_stock')

    # For safety, only allow POST deletion (could render a confirm page; keep simple)
    messages.error(request, 'Invalid request method for deletion.')
    return redirect('manage_stock')


@role_required('is_manager')
def manage_requests(request):
    status_filter = request.GET.get('status')
    qs = Request.objects.select_related('farmer').order_by('-date')
    if status_filter in ['Pending', 'Approved', 'Rejected']:
        qs = qs.filter(status=status_filter)

    context = {
        'requests_list': qs,
        'status_filter': status_filter or 'All',
    }
    return render(request, 'manager/manage_requests.html', context)


@role_required('is_manager')
def approve_request(request, request_id: int):
    req = get_object_or_404(Request, pk=request_id)
    if req.status != 'Pending':
        messages.warning(request, 'Only pending requests can be approved.')
        return redirect('manager_dashboard')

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

        form_values = {
            'chick_type': chick_type,
            'chick_breed': chick_breed,
            'quantity': quantity,
            'feeds_needed': feeds_needed,
            'feeds_quantity': feeds_quantity,
            'chicks_period': chicks_period,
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
            )
            messages.success(request, 'Request recorded successfully.')
            return redirect('sales_dashboard' if request.user.is_salesagent else 'navigation_dashboard')

    return render(request, 'sales/record_request.html', {'form_values': form_values})


# =====================
# Customer views
# =====================

@role_required('is_customer')
def customer_dashboard(request):
    # Currently, Request model doesn't link to the user. We show overall stats and recent requests.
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
    return render(request, 'customer/customer_dashboard.html', context)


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
# Optional task management (if Task model exists)
# =====================

def task_list(request):
    if Task is None:
        messages.error(request, 'Task model not available.')
        return redirect('navigation_dashboard')

    tasks = Task.objects.all()
    priority_choices = Task._meta.get_field('priority').choices
    status_choices = Task._meta.get_field('status').choices

    return render(request, 'tasks/list.html', {
        'tasks': tasks,
        'priority_choices': priority_choices,
        'status_choices': status_choices,
    })


def create_task(request):
    if Task is None:
        messages.error(request, 'Task model not available.')
        return redirect('navigation_dashboard')

    priority_choices = Task._meta.get_field('priority').choices
    status_choices = Task._meta.get_field('status').choices

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        priority = request.POST.get('priority')
        status = request.POST.get('status')

        task = Task(title=title, description=description, priority=priority, status=status)
        task.save()
        messages.success(request, 'Task added successfully.')
        return redirect('task_list')

    return render(request, 'tasks/tasks_list.html', {
        'priority_choices': priority_choices,
        'status_choices': status_choices,
    })


def update_task(request, task_id):
    if Task is None:
        messages.error(request, 'Task model not available.')
        return redirect('navigation_dashboard')

    task = get_object_or_404(Task, pk=task_id)

    priority_choices = Task._meta.get_field('priority').choices
    status_choices = Task._meta.get_field('status').choices

    if request.method == 'POST':
        for field in ['title', 'description', 'priority', 'status']:
            if field in request.POST:
                setattr(task, field, request.POST[field])

        if 'completed' in request.POST:
            if task.status == 'Complete':
                task.status = 'Incomplete'
            else:
                task.status = 'Complete'

        task.save()
        return redirect('task_list')

    return render(request, 'tasks/list.html', {
        'task': task,
        'priority_choices': priority_choices,
        'status_choices': status_choices,
    })


def delete_task(request, task_id):
    if Task is None:
        messages.error(request, 'Task model not available.')
        return redirect('navigation_dashboard')

    task = get_object_or_404(Task, pk=task_id)
    task.delete()
    return redirect('task_list')


def reset_tasks(request):
    if Task is None:
        messages.error(request, 'Task model not available.')
        return redirect('navigation_dashboard')

    Task.objects.all().delete()
    return redirect('task_list')
