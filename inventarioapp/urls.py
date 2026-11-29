from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name="inicio_inventario"),
    path('inventario/', views.inventario, name="inventario"),
    path('ahora/', views.ahora, name="inventario_ahora"),
    path('catalogo/', views.catalogo_productos, name='catalogo'),
    path('mantenedor-productos/', views.mantenedor_productos, name='mantenedor_productos'),
    path('editar-producto/<int:id>/', views.editar_producto, name='editar_producto'),
    path('eliminar-producto/<int:id>/', views.eliminar_producto, name='eliminar_producto'),
]