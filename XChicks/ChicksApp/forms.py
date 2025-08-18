from django.contrib.auth.forms import UserCreationForm
from django import forms
from .models import *
from django.forms.utils import ValidationError
from django.forms import ModelForm

# User creation form for different user types
class UserCreation(UserCreationForm):
    USER_TYPE_CHOICES = [
        ('manager', 'Brooder Manager'),
        ('sales_rep', 'Sales Representative'),
        ('customer', 'Young Farmer'),
    ]
    
    user_type = forms.ChoiceField(choices=USER_TYPE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    phone = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}))
    title = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mr'}))

    class Meta:
        model = Userprofile
        fields = ('username', 'email', 'phone', 'title', 'user_type', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Robert123'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'robert@gmail.com'}),
            
        }

    def save(self, commit=True):
        user = super(UserCreation, self).save(commit=False)
        user_type = self.cleaned_data.get('user_type')
        
        # Set user type flags
        if user_type == 'manager':
            user.is_manager = True
            user.is_staff = True
        elif user_type == 'sales_rep':
            user.is_salesagent = True
        elif user_type == 'customer':
            user.is_customer = True
            
        user.is_active = True
        
        if commit:
            user.save()
        return user

class FarmerRegistrationForm(ModelForm):
    class Meta:
        model = Farmer
        fields = '__all__'
        widgets = {
            'fullname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'nin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'National ID Number'}),
            'recommender_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Recommender Name'}),
            'recommender_nin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Recommender NIN'}),
            'tel_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'dob': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'farmer_type': forms.Select(attrs={'class': 'form-control'}),
        }

class RequestForm(ModelForm):
    class Meta:
        model = Request
        fields = ['chick_type', 'chick_breed', 'quantity', 'feeds_needed', 'feeds_quantity', 'chicks_period']
        widgets = {
            'chick_type': forms.Select(attrs={'class': 'form-control'}),
            'chick_breed': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Number of Chicks'}),
            'feeds_needed': forms.Select(attrs={'class': 'form-control'}),
            'feeds_quantity': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Number of Feed Bags'}),
            'chicks_period': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Chicks Age in Days'}),
        }

class StockForm(ModelForm):
    class Meta:
        model = Stock
        fields = ['batch_name', 'quantity', 'chick_type', 'chick_breed', 'chicks_age']
        widgets = {
            'batch_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Batch Name'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Quantity'}),
            'chick_type': forms.Select(attrs={'class': 'form-control'}),
            'chick_breed': forms.Select(attrs={'class': 'form-control'}),
            'chicks_age': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Age in Days'}),
        }
