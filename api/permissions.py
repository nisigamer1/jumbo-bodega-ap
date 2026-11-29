from rest_framework import permissions


def es_admin(user):
    return bool(
        user and user.is_authenticated and (
            user.is_superuser or user.is_staff or user.groups.filter(name='Admin').exists()
        )
    )


class EsAdminOSoloLectura(permissions.BasePermission):
    """
    - Admin: puede hacer GET, POST, PUT, PATCH, DELETE.
    - Usuario autenticado normal: solo puede hacer GET (lectura).
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return es_admin(request.user)