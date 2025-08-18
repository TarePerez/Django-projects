"""
URL configuration for xchicks project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
         
from django.contrib import admin
from django.urls import path

# Accessing the views file of our ChicksApp
from ChicksApp.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
    path('signup/', signup, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('', home, name='home'),
    path('homepage/', homepage, name='homepage'),
    path('nav/', navigation_dashboard, name='navigation_dashboard'),
    
    # Manager URLs
    path('manager/', manager_dashboard, name='manager_dashboard'),
    path('manager/stock/', manage_stock, name='manage_stock'),
    path('manager/stock/add/', add_stock, name='add_stock'),
    path('manager/stock/<int:price>/edit/', edit_stock, name='edit_stock'),
    path('manager/stock/<int:price>/delete/', delete_stock, name='delete_stock'),
    path('manager/requests/', manage_requests, name='manage_requests'),
    path('manager/approve/<int:request_id>/', approve_request, name='approve_request'),
    path('manager/reject/<int:request_id>/', reject_request, name='reject_request'),

    
    # Sales Representative URLs
    path('sales/', sales_dashboard, name='sales_dashboard'),
    path('sales/record-request/', record_request, name='record_request'),
    
    # Customer URLs
    path('customer/', customer_dashboard, name='customer_dashboard'),
    path('register-farmer/', register_farmer, name='register_farmer'),
    path('request-chicks/', request_chicks, name='request_chicks'),
    # Customer request management
    path('customer/requests/<int:request_id>/edit/', edit_request, name='edit_request'),
    path('customer/requests/<int:request_id>/delete/', delete_request, name='delete_request'),
    
    # Payment URLs
    path('payments/', payment_list, name='payment_list'),
    path('payments/record/', record_payment, name='record_payment'),
    path('payments/<int:payment_id>/edit/', edit_payment, name='edit_payment'),
    path('payments/<int:payment_id>/delete/', delete_payment, name='delete_payment'),
    
    # Reports URLs
    path('reports/', reports_dashboard, name='reports_dashboard'),
    path('reports/payments/', payment_reports, name='payment_reports'),
    path('reports/stock/', stock_reports, name='stock_reports'),
]

# Note: All URL patterns use a trailing slash for consistency. Ensure future patterns follow this convention.
