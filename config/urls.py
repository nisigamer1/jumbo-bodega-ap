from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usuarios.urls')),
    path('', include('bodegaApp.urls')),
    path('inventario/', include('inventarioapp.urls')),

    # Rutas API y Swagger (protegidas con login web)
    path('api/', include('api.urls')),
    path('api/schema/', login_required(SpectacularAPIView.as_view()), name='schema'),
    path('api/swagger/', login_required(SpectacularSwaggerView.as_view(url_name='schema')), name='swagger-ui'),
]