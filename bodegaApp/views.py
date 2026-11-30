import json
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.contrib.auth.models import User
from .models import Empleado, Producto, Departamento, AsignacionTurno


def inicio(request):
    return render(request, 'bodega/inicio.html')


def empleados(request):
    trabajadores = User.objects.select_related('perfilempleado').all()
    return render(request, 'bodega/empleados.html', {'trabajadores': trabajadores})


def productos(request):
    query = request.GET.get('q', '').strip()
    if query:
        productos_list = Producto.objects.filter(
            Q(nombre__icontains=query) |
            Q(codigo_barras__icontains=query) |
            Q(categoria__nombre__icontains=query)
        ).select_related('categoria')
    else:
        productos_list = Producto.objects.all().select_related('categoria')

    total_sala = productos_list.aggregate(total=Sum('stock_sala'))['total'] or 0
    total_bodega = productos_list.aggregate(total=Sum('stock_bodega'))['total'] or 0
    total_items = productos_list.count()

    return render(request, 'bodega/productos.html', {
        'productos': productos_list,
        'query': query,
        'total_sala': total_sala,
        'total_bodega': total_bodega,
        'total_items': total_items,
    })


def ahora(request):
    return render(request, 'bodega/ahora.html', {'fecha_actual': datetime.now()})


@login_required(login_url='login')
def mantenedor_turnos(request):
    es_gestor = (
        request.user.is_superuser
        or request.user.groups.filter(name__in=['Admin', 'Administrador', 'Supervisor']).exists()
    )

    if request.method == 'POST' and es_gestor:
        accion = request.POST.get('accion')

        if accion == 'crear':
            rut = request.POST.get('rut', '').strip()
            nombres = request.POST.get('nombres', '').strip()
            apellidos = request.POST.get('apellidos', '').strip()
            cargo = request.POST.get('cargo', '').strip()
            depto_id = request.POST.get('departamento')
            turno = request.POST.get('turno', 'MAÑANA')
            fecha_ingreso = request.POST.get('fecha_ingreso')

            if not all([rut, nombres, apellidos, cargo, depto_id, fecha_ingreso]):
                messages.error(request, 'Todos los campos son obligatorios.')
            elif Empleado.objects.filter(rut=rut).exists():
                messages.error(request, f'Ya existe un trabajador con el RUT {rut}.')
            else:
                Empleado.objects.create(
                    rut=rut,
                    nombres=nombres,
                    apellidos=apellidos,
                    cargo=cargo,
                    departamento_id=depto_id,
                    turno=turno,
                    fecha_ingreso=fecha_ingreso,
                )
                messages.success(request, f'Trabajador {nombres} {apellidos} registrado con turno {turno}.')
            return redirect('mantenedor_turnos')

        elif accion == 'cambiar_turno':
            emp_id = request.POST.get('empleado_id')
            nuevo_turno = request.POST.get('turno')
            emp = get_object_or_404(Empleado, id=emp_id)
            emp.turno = nuevo_turno
            emp.save()
            messages.success(request, f'Turno base de {emp.nombre_completo} actualizado a {nuevo_turno}.')
            return redirect('mantenedor_turnos')

        elif accion == 'asignar_calendario':
            emp_id = request.POST.get('empleado_id')
            fecha = request.POST.get('fecha')
            turno = request.POST.get('turno', 'MAÑANA')
            observacion = request.POST.get('observacion', '').strip()

            if not emp_id or not fecha:
                messages.error(request, 'Debes seleccionar un trabajador y una fecha.')
            else:
                emp = get_object_or_404(Empleado, id=emp_id)
                AsignacionTurno.objects.update_or_create(
                    empleado=emp,
                    fecha=fecha,
                    defaults={'turno': turno, 'observacion': observacion}
                )
                messages.success(request, f'Turno {turno} asignado a {emp.nombre_completo} para el {fecha}.')
            return redirect('mantenedor_turnos')

        elif accion == 'eliminar_calendario':
            asig_id = request.POST.get('asignacion_id')
            asig = get_object_or_404(AsignacionTurno, id=asig_id)
            asig.delete()
            messages.success(request, 'Asignación eliminada del calendario.')
            return redirect('mantenedor_turnos')

    empleados_list = Empleado.objects.select_related('departamento').all()
    departamentos = Departamento.objects.all()
    asignaciones = AsignacionTurno.objects.select_related('empleado', 'empleado__departamento').all()

    colores_turno = {
        'MAÑANA': '#f59e0b',
        'TARDE': '#0284c7',
        'NOCHE': '#1e293b',
    }

    eventos = []
    for a in asignaciones:
        eventos.append({
            'id': a.id,
            'title': f"{a.empleado.nombre_completo} ({a.turno})",
            'start': a.fecha.strftime('%Y-%m-%d'),
            'backgroundColor': colores_turno.get(a.turno, '#00843d'),
            'borderColor': colores_turno.get(a.turno, '#00843d'),
            'extendedProps': {
                'trabajador': a.empleado.nombre_completo,
                'rut': a.empleado.rut,
                'cargo': a.empleado.cargo,
                'turno': a.turno,
                'observacion': a.observacion or 'Sin observaciones',
            }
        })

    return render(request, 'bodega/mantenedor_turnos.html', {
        'empleados': empleados_list,
        'departamentos': departamentos,
        'turnos_choices': Empleado.TURNOS,
        'es_gestor': es_gestor,
        'eventos_json': json.dumps(eventos),
    })


@login_required(login_url='login')
def eliminar_empleado_turno(request, id):
    if request.user.is_superuser or request.user.groups.filter(name__in=['Admin', 'Administrador']).exists():
        emp = get_object_or_404(Empleado, id=id)
        emp.delete()
        messages.success(request, f'Registro de {emp.nombre_completo} eliminado.')
    else:
        messages.error(request, 'Solo un Administrador puede eliminar registros.')
    return redirect('mantenedor_turnos')