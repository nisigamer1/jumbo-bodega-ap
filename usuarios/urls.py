from django.urls import path
from . import views

urlpatterns = [
    path('logout/', views.logout_view, name='logout'),
    path('login/', views.login_view, name='login'),
    path('salir/', views.logout_view, name='salir'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('marcar-asistencia/', views.marcar_asistencia, name='marcar_asistencia'),
    path('mantenedor-usuarios/', views.mantenedor_usuarios, name='mantenedor_usuarios'),
    path('editar-usuario/<int:user_id>/', views.editar_usuario, name='editar_usuario'),
    path('eliminar-usuario/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('recuperar-password/', views.recuperar_password, name='recuperar_password'),
    path('cambiar-password/', views.cambiar_password, name='cambiar_password'),
    path('exportar-usuario/<int:user_id>/', views.exportar_trabajador_excel, name='exportar_trabajador_excel'),
    path('exportar-trabajador-pdf/<int:user_id>/', views.exportar_trabajador_pdf, name='exportar_trabajador_pdf'),
]