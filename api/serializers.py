from rest_framework import serializers
from bodegaApp.models import Empleado, Producto
from usuarios.models import Asistencia


# --- 1. EMPLEADO (Con filtrado de datos sensibles según rol) ---
class EmpleadoAdminSerializer(serializers.ModelSerializer):
    """El Admin ve TODOS los campos, incluidos datos sensibles (rut, fecha_ingreso, etc.)."""
    class Meta:
        model = Empleado
        fields = '__all__'

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
            if isinstance(data.get('turno'), str):
                data['turno'] = data['turno'].strip().upper()
        return super().to_internal_value(data)


class EmpleadoPublicoSerializer(serializers.ModelSerializer):
    """El Usuario normal NO ve datos sensibles (oculta rut y fecha_ingreso)."""
    class Meta:
        model = Empleado
        exclude = ['rut', 'fecha_ingreso']

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
            if isinstance(data.get('turno'), str):
                data['turno'] = data['turno'].strip().upper()
        return super().to_internal_value(data)


# --- 2. PRODUCTO (Con validaciones de negocio) ---
class ProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producto
        fields = '__all__'

    def validate_precio(self, value):
        if value <= 0:
            raise serializers.ValidationError("El precio debe ser mayor a $0.")
        return value

    def validate_stock(self, value):
        if value < 0:
            raise serializers.ValidationError("El stock no puede ser negativo.")
        return value


# --- 3. ASISTENCIA (Transacción) ---
class AsistenciaSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(source='usuario.username', read_only=True)

    class Meta:
        model = Asistencia
        fields = ['id', 'usuario', 'usuario_nombre', 'fecha', 'hora_entrada', 'hora_salida']
        extra_kwargs = {
            'usuario': {'required': False}
        }