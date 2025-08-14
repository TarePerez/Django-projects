from django.contrib import admin

# Register your models here.
from .models import *
admin.site.register(Userprofile)
admin.site.register(Farmer)
admin.site.register(Feedstock)