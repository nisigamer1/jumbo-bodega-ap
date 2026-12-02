from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, generics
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


class EmpleadoListaAPI(generics.ListCreateAPIView):
    queryset = Empleado.objects.all()
    permission_classes = [EsAdminOSoloLectura]

    def get_serializer_class(self):
        return EmpleadoAdminSerializer if es_admin(self.request.user) else EmpleadoPublicoSerializer


class EmpleadoDetalleAPI(generics.RetrieveUpdateDestroyAPIView):
    queryset = Empleado.objects.all()
    permission_classes = [EsAdminOSoloLectura]

    def get_serializer_class(self):
        return EmpleadoAdminSerializer if es_admin(self.request.user) else EmpleadoPublicoSerializer


class ProductoListaAPI(generics.ListCreateAPIView):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [EsAdminOSoloLectura]


class ProductoDetalleAPI(generics.RetrieveUpdateDestroyAPIView):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [EsAdminOSoloLectura]


# --- VIEWSETS (Para Swagger completo) ---
class EmpleadoViewSet(viewsets.ModelViewSet):
    queryset = Empleado.objects.all()
    permission_classes = [EsAdminOSoloLectura]

    def get_serializer_class(self):
        return EmpleadoAdminSerializer if es_admin(self.request.user) else EmpleadoPublicoSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [EsAdminOSoloLectura]


class AsistenciaViewSet(viewsets.ModelViewSet):
    serializer_class = AsistenciaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if es_admin(self.request.user):
            return Asistencia.objects.all().order_by('-fecha')
        return Asistencia.objects.filter(usuario=self.request.user).order_by('-fecha')

    def perform_create(self, serializer):
        if es_admin(self.request.user) and serializer.validated_data.get('usuario'):
            serializer.save()
        else:
            serializer.save(usuario=self.request.user)

    def perform_update(self, serializer):
        if es_admin(self.request.user):
            serializer.save()
        else:
            serializer.save(usuario=self.request.user)


@login_required
def consola_api(request):
    if not es_admin(request.user):
        return redirect('dashboard')
    return render(request, 'api/consola_api.html')