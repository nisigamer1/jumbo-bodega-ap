from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import EmpleadoViewSet, ProductoViewSet, AsistenciaViewSet, consola_api

router = DefaultRouter()
router.register(r'empleados', EmpleadoViewSet, basename='empleado')
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'asistencias', AsistenciaViewSet, basename='asistencia')

urlpatterns = [
    # Consola visual intuitiva
    path('consola/', consola_api, name='consola_api'),

    # Endpoints de Autenticación JWT
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Endpoints del Router (empleados, productos, asistencias)
    path('', include(router.urls)),
]