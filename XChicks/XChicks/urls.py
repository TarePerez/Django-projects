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
    path('', login_view, name='login'),
    path('menu/', menu, name='menu'),
    path('home/', home, name='home'),
    path('manager_bashboard/', manager_bashboard, name='manager_bashboard'),
    path('request/', request, name='request'),
    path('payments/', payments, name='payments'),
]

# Note: All URL patterns use a trailing slash for consistency. Ensure future patterns follow this convention.