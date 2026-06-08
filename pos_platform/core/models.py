from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager


class Store(models.Model):
    name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=[('active','Active'),('suspended','Suspended')], default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.status})"

class UserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError("The Username must be set")
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        # Force password change unless role is admin
        if user.role != 'admin':
            user.must_change_password = True
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        user = self.create_user(username, password, **extra_fields)
        user.must_change_password = False  # system admin exempt
        user.save(using=self._db)
        return user

class User(AbstractBaseUser, PermissionsMixin):
    store = models.ForeignKey("Store", on_delete=models.CASCADE, null=True, blank=True)
    username = models.CharField(max_length=50, unique=True)
    email = models.EmailField(null=True, blank=True)
    role = models.CharField(max_length=20, choices=[
        ('owner','Owner'),('manager','Manager'),('cashier','Cashier'),('admin','Admin')
    ])
    status = models.CharField(max_length=20, choices=[('active','Active'),('inactive','Inactive')], default='active')

    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    # 🔑 New field
    must_change_password = models.BooleanField(default=True)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"

class Product(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50)
    brand = models.CharField(max_length=50, null=True, blank=True)
    barcode = models.CharField(max_length=50, unique=True, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

class Inventory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()

class Sale(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)  # ✅ rename
    sale_date = models.DateTimeField(auto_now_add=True)


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

class Payment(models.Model):
    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('mobile', 'Mobile Money'),
        ('bank', 'Bank Transfer'),
        ('telebirr', 'Telebirr'),
    ]

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PAYMENT_CHOICES)
    payment_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sale.id} - {self.method} - {self.amount}"

class Refund(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    reason = models.TextField(null=True, blank=True)
    refund_date = models.DateTimeField(auto_now_add=True)

class Subscription(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    plan = models.CharField(max_length=20, choices=[('trial','Trial'),('monthly','Monthly'),('yearly','Yearly')])
    status = models.CharField(max_length=20, choices=[('active','Active'),('expired','Expired')], default='active')
    start_date = models.DateField()
    end_date = models.DateField()

class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=100)
    entity = models.CharField(max_length=50, null=True, blank=True)
    entity_id = models.IntegerField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
