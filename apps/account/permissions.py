from rest_framework.permissions import BasePermission


class IsArtist(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "artist"


class IsPromoter(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "promoter"


class IsAgency(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "agency"
