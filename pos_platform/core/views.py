# Django & DRF imports
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import F
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django.template.loader import render_to_string
from django.http import HttpResponse

# Local imports
from .mixins import AuditLogMixin
from .models import (
    AuditLog,
    Inventory,
    Payment,
    Product,
    Refund,
    Sale,
    SaleItem,
    Store,
    Subscription,
    User,
)

from .permissions import (
    IsAdmin,
    IsCashier,
    IsOwner,
    IsOwnerOrManager,
)

from .serializers import (
    AuditLogSerializer,
    InventorySerializer,
    PaymentSerializer,
    ProductSerializer,
    RefundSerializer,
    SaleItemSerializer,
    SaleSerializer,
    StoreSerializer,
    SubscriptionSerializer,
    UserSerializer,
)


class IsAdminOrOwner(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False

        if user.role == "admin":
            return True

        if user.role == "owner":
            return view.action in ["list", "retrieve", "create"]

        return False


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        try:
            user = User.objects.get(username=request.data["username"])

            if user.must_change_password and user.role != "admin":
                return Response(
                    {"detail": "Password change required"},
                    status=status.HTTP_403_FORBIDDEN,
                )

        except User.DoesNotExist:
            pass

        return response


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        new_password = request.data.get("new_password")

        if not new_password:
            return Response(
                {"detail": "New password required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            return Response(
                {"new_password": exc.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.password = make_password(new_password)
        user.must_change_password = False
        user.save()

        return Response(
            {"detail": "Password changed successfully"},
            status=status.HTTP_200_OK,
        )


class StoreViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Store.objects.all()
    serializer_class = StoreSerializer
    permission_classes = [IsOwnerOrManager | IsAdmin]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["name"]
    search_fields = ["name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]


class UserViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrOwner]
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["username", "email"]
    ordering_fields = [
        "last_login",
        "username",
        "email",
        "role",
        "status",
    ]
    ordering = ["username"]

    def get_queryset(self):
        user = self.request.user

        if user.role == "owner":
            return User.objects.filter(
                store=user.store
            ).exclude(role="admin")

        return User.objects.all()

    def perform_create(self, serializer):
        if self.request.user.role == "owner":
            user = serializer.save(
                store=self.request.user.store
            )
        else:
            user = serializer.save()

        self.log_action(user, "Created User")


class ProductViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsOwnerOrManager | IsAdmin]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["store", "price"]
    search_fields = ["name"]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at"]

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[
            IsCashier | IsOwnerOrManager | IsAdmin
        ],
    )
    def lookup(self, request):
        barcode = request.query_params.get("barcode")

        try:
            product = Product.objects.get(
                barcode=barcode
            )
            serializer = self.get_serializer(product)
            return Response(serializer.data)

        except Product.DoesNotExist:
            return Response(
                {"detail": "Product not found"},
                status=404,
            )


class InventoryViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer
    permission_classes = [IsOwnerOrManager | IsAdmin]
    filter_backends = [
        DjangoFilterBackend,
        filters.OrderingFilter,
    ]
    filterset_fields = ["store", "product"]
    ordering_fields = ["quantity"]

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[
            IsOwnerOrManager | IsAdmin
        ],
    )
    def stock_report(self, request):
        report = Inventory.objects.values(
            product_name=F("product__name"),
            quantity=F("quantity"),
        )

        return Response(list(report))


class SaleViewSet(AuditLogMixin, viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    permission_classes = [
        IsCashier | IsOwnerOrManager | IsAdmin
    ]
    filter_backends = [
        DjangoFilterBackend,
        filters.OrderingFilter,
    ]
    filterset_fields = [
        "store",
        "user",
        "sale_date",
    ]
    ordering_fields = [
        "sale_date",
        "total_amount",
    ]
    ordering = ["-sale_date"]

    def get_queryset(self):
        if self.request.user.role == "cashier":
            return Sale.objects.filter(
                user=self.request.user
            )

        return Sale.objects.all()

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[
            IsCashier | IsOwnerOrManager | IsAdmin
        ],
    )
    def receipt(self, request, pk=None):
        sale = self.get_object()

        items = SaleItem.objects.filter(
            sale=sale
        )

        html = render_to_string(
            "core/receipt.html",
            {
                "sale": sale,
                "items": items,
            },
        )

        return HttpResponse(html)


class SaleItemViewSet(
    AuditLogMixin,
    viewsets.ModelViewSet
):
    queryset = SaleItem.objects.all()
    serializer_class = SaleItemSerializer
    permission_classes = [
        IsCashier | IsOwnerOrManager | IsAdmin
    ]


class PaymentViewSet(
    AuditLogMixin,
    viewsets.ModelViewSet
):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [
        IsCashier | IsOwnerOrManager | IsAdmin
    ]


class RefundViewSet(
    AuditLogMixin,
    viewsets.ModelViewSet
):
    queryset = Refund.objects.all()
    serializer_class = RefundSerializer
    permission_classes = [
        IsOwnerOrManager | IsAdmin
    ]


class SubscriptionViewSet(
    AuditLogMixin,
    viewsets.ModelViewSet
):
    queryset = Subscription.objects.all()
    serializer_class = SubscriptionSerializer
    permission_classes = [
        IsOwnerOrManager | IsAdmin
    ]


class AuditLogViewSet(viewsets.ModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [
        IsAdmin | IsOwner
    ]
    filter_backends = [
        filters.OrderingFilter
    ]
    ordering_fields = ["timestamp"]
    ordering = ["-timestamp"]

    def get_queryset(self):
        user = self.request.user

        if user.role == "owner":
            return AuditLog.objects.filter(
                user__store=user.store
            )

        return AuditLog.objects.all()
