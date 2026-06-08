from django.db.models import Sum
from rest_framework import serializers
from .models import Store, User, Product, Inventory, Sale, SaleItem, Payment, Refund, Subscription, AuditLog

class StoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source="store.name", read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",            # ✅ include password for write
            "role",
            "role_display",
            "status",
            "is_active",
            "must_change_password",
            "store",
            "store_name",
            "last_login",
        ]
        extra_kwargs = {
            "password": {"write_only": True},  # ✅ never expose password
        }

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = super().create(validated_data)
        if password:
            user.set_password(password)        # ✅ hash password
        # enforce password change for non-admins
        if user.role != "admin":
            user.must_change_password = True
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)    # ✅ hash on update too
            instance.must_change_password = False
        instance.save()
        return instance

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class InventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Inventory
        fields = '__all__'

class SaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sale
        fields = '__all__'

class SaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleItem
        fields = '__all__'

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'

    def validate(self, data):
        sale = data.get('sale')
        amount = data.get('amount')

        # ✅ Ensure payment amount does not exceed sale total
        if sale and amount and amount > sale.total_amount:
            raise serializers.ValidationError("Payment exceeds sale total")

        # ✅ Ensure method is one of the defined choices
        valid_methods = [choice[0] for choice in Payment.PAYMENT_CHOICES]
        if data.get('method') not in valid_methods:
            raise serializers.ValidationError("Invalid payment method")

        return data


class RefundSerializer(serializers.ModelSerializer):
    class Meta:
        model = Refund
        fields = '__all__'

    def validate(self, data):
        quantity = data.get('quantity')
        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError("Refund quantity must be positive")

        sale = data.get('sale')
        product = data.get('product')
        sold_quantity = (
            SaleItem.objects
            .filter(sale=sale, product=product)
            .aggregate(total=Sum('quantity'))['total']
        )

        if not sold_quantity:
            raise serializers.ValidationError("Product was not part of this sale")

        if quantity is not None and quantity > sold_quantity:
            raise serializers.ValidationError("Refund quantity exceeds quantity sold")

        return data


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = '__all__'

class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user",
            "action",
            "entity",
            "entity_id",
            "timestamp",
        ]

