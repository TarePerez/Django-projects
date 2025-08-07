from django.contrib.auth.forms import UserCreationForm
from django import *
from .models import *
from django.forms.utils import ValidationError
from django.forms import ModelForm

# this 
class UserCreation(UserCreationForm):

  class Meta:
    model = Userprofile
    fields = "__all__"

    def save(self, commit = True):
      user = super(UserCreation,self).save(commit = False)
      if commit:
           user.is_active =True
           user.is_staff = True
           user.save()
      return user