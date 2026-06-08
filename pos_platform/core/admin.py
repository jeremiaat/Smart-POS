from django.contrib import admin
from .models import Store, User, Product, Inventory, Sale, SaleItem, Payment, Refund, Subscription, AuditLog

admin.site.register(Store)
admin.site.register(User)
admin.site.register(Product)
admin.site.register(Inventory)
admin.site.register(Sale)
admin.site.register(SaleItem)
admin.site.register(Payment)
admin.site.register(Refund)
admin.site.register(Subscription)
admin.site.register(AuditLog)
