from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsStaffRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in {"ADMIN", "TECHNICIAN"})

class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "ADMIN")

class PublicReadStaffWrite(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.role in {"ADMIN", "TECHNICIAN"})

class PublicReadAdminWrite(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS: return True
        return bool(request.user and request.user.is_authenticated and request.user.role == "ADMIN")
