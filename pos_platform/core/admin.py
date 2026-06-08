from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from .models import (
    Store, User, Product, Inventory, Sale, SaleItem,
    Payment, Refund, Subscription, AuditLog,
)


class UserCreationForm(forms.ModelForm):
    """Create users with a hashed password and a confirmation field."""

    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Password confirmation", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("username", "email", "role", "status", "store")

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    """Edit users; the password is shown as a read-only hash, not editable text."""

    password = ReadOnlyPasswordHashField(
        label="Password",
        help_text=(
            "Raw passwords are not stored, so there is no way to see this "
            "user's password, but you can change it using "
            '<a href="../password/">this form</a>.'
        ),
    )

    class Meta:
        model = User
        fields = (
            "username", "email", "password", "role", "status", "store",
            "is_active", "is_staff", "must_change_password",
        )


class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    form = UserChangeForm
    model = User

    list_display = ("username", "email", "role", "status", "is_active", "is_staff")
    list_filter = ("role", "status", "is_active", "is_staff")
    search_fields = ("username", "email")
    ordering = ("username",)
    filter_horizontal = ("groups", "user_permissions")

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Info", {"fields": ("email", "role", "status", "store")}),
        ("Flags", {"fields": ("must_change_password",)}),
        ("Permissions", {
            "fields": (
                "is_active", "is_staff", "is_superuser",
                "groups", "user_permissions",
            ),
        }),
        ("Important dates", {"fields": ("last_login",)}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "username", "email", "role", "status", "store",
                "password1", "password2",
            ),
        }),
    )


admin.site.register(User, UserAdmin)
admin.site.register(Store)
admin.site.register(Product)
admin.site.register(Inventory)
admin.site.register(Sale)
admin.site.register(SaleItem)
admin.site.register(Payment)
admin.site.register(Refund)
admin.site.register(Subscription)
admin.site.register(AuditLog)
