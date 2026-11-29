from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EmpleadoViewSet, ProductoViewSet, AsistenciaViewSet,
    EmpleadoListaAPI, EmpleadoDetalleAPI,
    ProductoListaAPI, ProductoDetalleAPI,
)

router = DefaultRouter()
router.register(r'empleados', EmpleadoViewSet, basename='empleado')
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'asistencias', AsistenciaViewSet, basename='asistencia')

urlpatterns = [
    # Rutas estilo guía del profesor (Browsable API con botones GET/POST/PUT/DELETE)
    path('empleados_lista/', EmpleadoListaAPI.as_view(), name='empleados_lista'),
    path('empleados_detalle/<int:pk>/', EmpleadoDetalleAPI.as_view(), name='empleados_detalle'),
    path('productos_lista/', ProductoListaAPI.as_view(), name='productos_lista'),
    path('productos_detalle/<int:pk>/', ProductoDetalleAPI.as_view(), name='productos_detalle'),

    # Rutas Router / Swagger
    path('', include(router.urls)),
]