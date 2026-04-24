from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from datetime import datetime

# ====================== CUSTOM USER MODEL ======================
class User(AbstractUser):
    email = models.EmailField(unique=True)
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('vendor', 'Vendor'),
        ('admin', 'Admin'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    bank_balance = models.DecimalField(max_digits=12, decimal_places=2, default=100000.00)

    def __str__(self):
        return self.username


# ====================== BOOKING MODEL ======================
class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    equipment_name = models.CharField(max_length=200)
    equipment_id = models.IntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    days = models.IntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    booking_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')

    def __str__(self):
        return f"{self.user.username} - {self.equipment_name} ({self.start_date} to {self.end_date})"


# ====================== EQUIPMENT MODEL ======================
class Equipment(models.Model):
    LISTING_TYPES = [
        ('rent', 'Rent'),
        ('sale', 'Sale'),
        ('both', 'Both'),
    ]
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='equipment_listings')
    name = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=100)
    condition = models.CharField(max_length=50)
    location = models.CharField(max_length=200)
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    listing_type = models.CharField(max_length=10, choices=LISTING_TYPES)
    quantity_available = models.IntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to='equipment_images/', null=True, blank=True)

    def __str__(self):
        return f"{self.name} by {self.owner.username}"


# ====================== TRANSACTION MODEL ======================
class Transaction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    card_number = models.CharField(max_length=19)  # last 4 digits stored
    card_type = models.CharField(max_length=20)
    status = models.CharField(max_length=20)
    transaction_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.amount} - {self.status}"


# ====================== MAINTENANCE MODELS ======================
class MaintenanceLog(models.Model):
    SERVICE_TYPES = [
        ('preventive', 'Preventive'),
        ('corrective', 'Corrective'),
        ('emergency', 'Emergency'),
        ('cleaning', 'Cleaning'),
        ('software', 'Software Update'),
    ]
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='maintenance_logs')
    date = models.DateField(auto_now_add=True)
    technician = models.CharField(max_length=100)
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    description = models.TextField()
    next_due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.equipment.name} - {self.service_type} on {self.date}"


class CalibrationSchedule(models.Model):
    equipment = models.OneToOneField(Equipment, on_delete=models.CASCADE, related_name='calibration')
    last_calibration = models.DateField(null=True, blank=True)
    next_calibration = models.DateField()
    reminder_sent = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.equipment.name} next cal: {self.next_calibration}"


class DowntimeRecord(models.Model):
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='downtime_records')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    reason = models.TextField()
    resolved = models.BooleanField(default=False)

    def duration_hours(self):
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() / 3600
        return (datetime.now() - self.start_time).total_seconds() / 3600

    def __str__(self):
        return f"{self.equipment.name} downtime: {self.start_time}"


class EquipmentDocument(models.Model):
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='equipment_docs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title