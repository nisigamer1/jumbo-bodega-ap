from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from bodegaApp.models import Empleado, Producto
from usuarios.models import Asistencia
from .permissions import EsAdminOSoloLectura, es_admin
from .serializers import (
    EmpleadoAdminSerializer,
    EmpleadoPublicoSerializer,
    ProductoSerializer,
    AsistenciaSerializer,
)


class EmpleadoViewSet(viewsets.ModelViewSet):
    """
    Mantenedor 1: Empleados (y turnos).
    - Admin: CRUD completo y ve todos los campos sensibles.
    - Usuario: Solo lectura y sin campos sensibles (rut / fecha_ingreso).
    """
    queryset = Empleado.objects.all()
    permission_classes = [EsAdminOSoloLectura]

    def get_serializer_class(self):
        if es_admin(self.request.user):
            return EmpleadoAdminSerializer
        return EmpleadoPublicoSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    """
    Mantenedor 2: Productos.
    - Admin: CRUD completo.
    - Usuario: Solo lectura.
    """
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [EsAdminOSoloLectura]


class AsistenciaViewSet(viewsets.ModelViewSet):
    """
    Transacción: Asistencia.
    - Admin: Ve y gestiona las asistencias de todos.
    - Usuario: Solo ve y registra sus propias asistencias.
    """
    serializer_class = AsistenciaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if es_admin(self.request.user):
            return Asistencia.objects.all().order_by('-fecha')
        return Asistencia.objects.filter(usuario=self.request.user).order_by('-fecha')

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)