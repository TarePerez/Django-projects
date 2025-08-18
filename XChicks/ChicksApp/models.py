from django.db import models
from django.conf import settings # For ForeignKey to user
#Extending the super User class for us to create our own users.
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

# Create your models here.
class Userprofile(AbstractUser):
   is_salesagent = models.BooleanField(default=False)
   is_manager = models.BooleanField(default=False)
   is_customer = models.BooleanField(default=False)
   phone = models.CharField(max_length=50, unique=True)
   title = models.CharField(max_length=30, blank=True, null=True)

   def __str__(self):
       return str(self.username)

   # Customizing the database table name
   class Meta:
       # We are creating a table name called farmer users
       db_table = "farmer_users"
       # Human-readable singular name
       verbose_name = "User"
       # Human-readable plural name
       verbose_name_plural = "Users"

class Stock(models.Model):
   CHICK_TYPE_CHOICES = [
        ('Broiler', 'Broiler'),
        ('Layer', 'Layer')
    ]
   CHICK_BREED_CHOICES = [
        ('Local', 'Local'),
        ('Exotic', 'Exotic')
    ]
    
   batch_name = models.CharField(max_length=255, unique=True)
   quantity = models.PositiveIntegerField()
   date_added = models.DateField(auto_now_add=True)
   chick_type = models.CharField(max_length=20, choices=CHICK_TYPE_CHOICES)
   chick_breed = models.CharField(max_length=20, choices=CHICK_BREED_CHOICES)
   price = models.PositiveIntegerField(primary_key=True)
   registered_by = models.ForeignKey(
      # refers to the model specified in your project's settings.
       #When the referenced object (the related object) is deleted, set this ForeignKey field to NULL instead of deleting the object that contains this ForeignKey.
      settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
      )
   chicks_age = models.PositiveIntegerField()

   def __str__(self):
        return self.batch_name


class Feedstock(models.Model):
  FEEDS_TYPE_CHOICES = [
        ('Starter Feeds', 'Starter Feeds'),
        ('Grower Feeds', 'Grower Feeds'),
        ('Layer Feeds', 'Layer Feeds'),
        ('Broiler Feeds', 'Broiler Feeds')
      ]
  FEEDS_BRAND_CHOICES = [
        ('Unga Millers (U) Ltd', 'Unga Millers (U) Ltd'),
        ('Ugachick Poultry Breeders Ltd', 'Ugachick Poultry Breeders Ltd'),
        ('Kaffiika Animal Feeds', 'Kaffiika Animal Feeds'),
        ('Biyinzika Poultry International Limited', 'Biyinzika Poultry International Limited')
      ]

  feeds_name = models.CharField(max_length=50)
  quantity = models.PositiveIntegerField()
  unit_price = models.PositiveIntegerField()
  cost_price = models.PositiveIntegerField()
  feeds_type = models.CharField(max_length=30, choices=FEEDS_TYPE_CHOICES)
  feeds_brand = models.CharField(max_length=50, choices=FEEDS_BRAND_CHOICES)
  feeds_supplier = models.CharField(max_length=50)
  date = models.DateField(auto_now_add=True)

  def __str__(self):
      return self.feeds_name


class Farmer(models.Model):
    FARMER_TYPE_CHOICES = [
        ('Starter', 'Starter'),
        ('Returning', 'Returning')
    ]
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female')
    ]

    fullname = models.CharField(max_length=50)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True)
    nin = models.CharField(max_length=30, unique=True)
    recommender_name = models.CharField(max_length=50)
    recommender_nin = models.CharField(max_length=30)
    tel_number = models.CharField(max_length=15)
    dob = models.DateField()
    farmer_type = models.CharField(max_length=15, choices=FARMER_TYPE_CHOICES)
    #id_image = models.ImageField(upload_to='id_uploads/')

    def __str__(self):
         return self.fullname

# This allows you to add read-only attributes to your model instances not part of database
    @property
    def age(self):
        from datetime import date
        # Get the date today
        today = date.today()
        # Calculates the difference in years between today and the date of birth.
        return today.year - self.dob.year - ((today.month, today.day) < (self.dob.month, self.dob.day))


class Request(models.Model):
     CHICK_TYPE_CHOICES = [
        ('Broiler', 'Broiler'),
        ('Layer', 'Layer')   
      ]
     CHICK_BREED_CHOICES = [
        ('Local', 'Local'),
        ('Exotic', 'Exotic')
      ]
     STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected')
      ]
     FEEDS_NEEDED_CHOICES = [
        ('Yes', 'Yes'),
        ('No', 'No') ]
     DELIVERED_CHOICES = [
        ('Yes', 'Yes'),
        ('No', 'No')
     ]

     farmer = models.ForeignKey(Farmer, on_delete=models.SET_NULL, null=True)
     chick_type = models.CharField(max_length=20, choices=CHICK_TYPE_CHOICES)
     chick_breed = models.CharField(max_length=15, choices=CHICK_BREED_CHOICES)
     quantity = models.PositiveIntegerField()
     date = models.DateTimeField(auto_now_add=True)
     status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Pending')
     feeds_needed = models.CharField(max_length=10, choices=FEEDS_NEEDED_CHOICES)
     feeds_quantity = models.PositiveIntegerField(null=True, blank=True)
     chicks_period = models.PositiveIntegerField()
     delivered = models.CharField(max_length=10, choices=DELIVERED_CHOICES, default='No')
     approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_requests')
     approved_date = models.DateTimeField(null=True, blank=True)

     def __str__(self):
          return f"Request by {self.farmer.fullname} - {self.status}"


class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('Cash', 'Cash'),
        ('Mobile Money', 'Mobile Money'),
        ('Bank Transfer', 'Bank Transfer')
    ]
    
    payer_name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    farmer = models.ForeignKey(Farmer, on_delete=models.SET_NULL, null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    date_recorded = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Payment: {self.payer_name} - ${self.amount}"
        
    class Meta:
        ordering = ['-payment_date']
