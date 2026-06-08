from rest_framework.permissions import BasePermission


def _has_role(request, roles):
    user = request.user
    return bool(user and user.is_authenticated and user.role in roles)


class IsOwner(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request, ['owner'])

class IsOwnerOrManager(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request, ['owner', 'manager'])

class IsCashier(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request, ['cashier'])

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request, ['admin'])
