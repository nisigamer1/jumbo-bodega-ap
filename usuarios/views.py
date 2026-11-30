import os
import random
import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import AuthenticationForm
from django.http import JsonResponse, HttpResponse
from django.utils import timezone

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from .models import Asistencia, PerfilEmpleado
from usuarios.forms import EditarUsuarioForm, CrearUsuarioForm


def _obtener_o_crear_perfil(user):
    """Obtiene o crea el perfil sin importar si la FK se llama 'user' o 'usuario'."""
    if hasattr(PerfilEmpleado, 'user'):
        perfil, _ = PerfilEmpleado.objects.get_or_create(user=user)
    else:
        perfil, _ = PerfilEmpleado.objects.get_or_create(usuario=user)
    return perfil


def _asignar_sueldo(perfil, monto):
    """Asigna el sueldo sin importar si el campo es 'sueldo_base' o 'sueldo'."""
    if monto is None:
        return
    if hasattr(perfil, 'sueldo_base'):
        perfil.sueldo_base = monto
    elif hasattr(perfil, 'sueldo'):
        perfil.sueldo = monto
    perfil.save()


def _leer_sueldo(perfil):
    """Lee el sueldo de forma segura."""
    return getattr(perfil, 'sueldo_base', getattr(perfil, 'sueldo', 0))


def _buscar_logo_jumbo():
    """Busca el logo de Jumbo priorizando static/images/USUARIO.png."""
    rutas_posibles = [
        os.path.join(settings.BASE_DIR, 'static', 'images', 'USUARIO.png'),
        os.path.join(settings.BASE_DIR, 'usuarios', 'static', 'images', 'USUARIO.png'),
        os.path.join(settings.BASE_DIR, 'static', 'img', 'logo_jumbo.png'),
        os.path.join(settings.BASE_DIR, 'static', 'images', 'jumbo.png'),
    ]
    for ruta in rutas_posibles:
        if os.path.exists(ruta):
            return ruta
    return None


@login_required(login_url='login')
def editar_usuario(request, user_id):
    usuario = get_object_or_404(User, id=user_id)
    perfil = _obtener_o_crear_perfil(usuario)

    if request.method == 'POST':
        form = EditarUsuarioForm(request.POST, instance=usuario)
        if form.is_valid():
            nuevo_sueldo = form.cleaned_data.get('sueldo_base')
            if nuevo_sueldo is None or nuevo_sueldo <= 0:
                messages.error(request, 'El sueldo base debe ser mayor a $0.')
                return render(request, 'usuarios/editar_usuario.html', {'form': form, 'usuario': usuario})

            user = form.save()

            # 1. Guardar Grupo
            grupo = form.cleaned_data.get('grupo')
            user.groups.clear()
            if grupo:
                user.groups.add(grupo)

            # 2. Guardar Sueldo en el Perfil
            _asignar_sueldo(perfil, nuevo_sueldo)

            messages.success(request, f'Usuario {user.username} actualizado correctamente.')
            return redirect('mantenedor_usuarios')
    else:
        grupo_actual = usuario.groups.first()
        form = EditarUsuarioForm(
            instance=usuario,
            initial={'grupo': grupo_actual, 'sueldo_base': _leer_sueldo(perfil)}
        )

    return render(request, 'usuarios/editar_usuario.html', {'form': form, 'usuario': usuario})


@login_required(login_url='login')
def mantenedor_usuarios(request):
    if request.method == 'POST':
        form_crear = CrearUsuarioForm(request.POST)
        if form_crear.is_valid():
            sueldo = form_crear.cleaned_data.get('sueldo') or 0
            if sueldo <= 0:
                messages.error(request, 'El sueldo base debe ser mayor a $0.')
            else:
                username = form_crear.cleaned_data['username']
                email = form_crear.cleaned_data['email']
                password = form_crear.cleaned_data['password']
                grupo = form_crear.cleaned_data['grupo']

                # 1. Crear el usuario base de Django
                nuevo_usuario = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                # 2. Asignarle el Grupo seleccionable
                if grupo:
                    nuevo_usuario.groups.add(grupo)

                # 3. Crear perfil y asignar sueldo sin fallar
                perfil = _obtener_o_crear_perfil(nuevo_usuario)
                _asignar_sueldo(perfil, sueldo)

                messages.success(request, f'Usuario {username} creado con éxito.')
                return redirect('mantenedor_usuarios')
        else:
            messages.error(request, 'Revisa los datos ingresados. Puede que el usuario ya exista.')
    else:
        form_crear = CrearUsuarioForm()

    usuarios = User.objects.all()
    lista_usuarios = []
    for u in usuarios:
        p = _obtener_o_crear_perfil(u)
        lista_usuarios.append({
            'user': u,
            'sueldo': _leer_sueldo(p)
        })

    return render(request, 'usuarios/mantenedor_usuarios.html', {
        'usuarios': lista_usuarios,
        'form_crear': form_crear
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'usuarios/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required(login_url='login')
def dashboard_view(request):
    return render(request, 'usuarios/dashboard_admin.html')


@login_required(login_url='login')
def marcar_asistencia(request):
    if request.method == 'POST':
        tipo = request.POST.get('tipo')
        hoy = timezone.now().date()
        ahora = timezone.now().time()
        usuario = request.user

        asistencia, created = Asistencia.objects.get_or_create(usuario=usuario, fecha=hoy)

        if tipo == 'entrada':
            if asistencia.hora_entrada:
                return JsonResponse({'status': 'info', 'title': 'Aviso', 'msg': 'Ya registraste tu entrada el día de hoy.'})

            asistencia.hora_entrada = ahora
            asistencia.save()

            if ahora > datetime.time(8, 15):
                return JsonResponse({'status': 'warning', 'title': 'Llegada Atrasada', 'msg': 'Se ha registrado tu entrada, pero fuera del horario establecido.'})

            return JsonResponse({'status': 'success', 'title': '¡Bienvenido!', 'msg': 'Entrada registrada a tiempo.'})

        elif tipo == 'salida':
            if not asistencia.hora_entrada:
                return JsonResponse({'status': 'error', 'title': 'Error', 'msg': 'No puedes marcar salida sin registrar tu entrada primero.'})

            if asistencia.hora_salida:
                return JsonResponse({'status': 'info', 'title': 'Aviso', 'msg': 'Ya registraste tu salida el día de hoy.'})

            asistencia.hora_salida = ahora
            asistencia.save()

            if ahora > datetime.time(18, 0):
                return JsonResponse({'status': 'warning', 'title': 'Turno Extendido', 'msg': 'Estás marcando salida más tarde de lo correspondiente.'})

            return JsonResponse({'status': 'success', 'title': '¡Buen trabajo!', 'msg': 'Salida registrada correctamente.'})

    return JsonResponse({'status': 'error', 'title': 'Error', 'msg': 'Método no permitido.'}, status=405)


@login_required(login_url='login')
def eliminar_usuario(request, user_id):
    if request.user.is_superuser or request.user.groups.filter(name='Admin').exists():
        usuario = get_object_or_404(User, id=user_id)
        if usuario != request.user:
            usuario.delete()
            messages.success(request, f'Usuario {usuario.username} eliminado correctamente.')
        else:
            messages.error(request, 'No puedes eliminar tu propio usuario activo.')
    else:
        messages.error(request, 'No tienes permisos para realizar esta acción.')
    return redirect('mantenedor_usuarios')


def recuperar_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            nueva_clave = str(random.randint(100000, 999999))
            user.set_password(nueva_clave)
            user.save()

            asunto = 'Restablecimiento de Contraseña - Portal Jumbo'
            mensaje = (
                f'Hola {user.username},\n\n'
                f'Se ha solicitado la recuperación de tu cuenta.\n'
                f'Tu nueva clave temporal es: {nueva_clave}\n\n'
                f'Ingresa al sistema y cámbiala lo antes posible.'
            )

            send_mail(asunto, mensaje, 'azns09.com@gmail.com', [email], fail_silently=False)
            messages.success(request, 'Te hemos enviado una nueva clave temporal a tu correo.')
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, 'No existe ninguna cuenta asociada a ese correo electrónico.')

    return render(request, 'usuarios/recuperar.html')


@login_required(login_url='login')
def cambiar_password(request):
    if request.method == 'POST':
        clave_actual = request.POST.get('clave_actual')
        nueva_clave = request.POST.get('nueva_clave')
        confirmar_clave = request.POST.get('confirmar_clave')

        if not request.user.check_password(clave_actual):
            messages.error(request, 'La contraseña actual es incorrecta.')
        elif nueva_clave != confirmar_clave:
            messages.error(request, 'Las contraseñas nuevas no coinciden.')
        else:
            request.user.set_password(nueva_clave)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, '¡Tu contraseña ha sido actualizada con éxito!')
            return redirect('dashboard')

    return render(request, 'usuarios/cambiar_password.html')


@login_required(login_url='login')
def exportar_trabajador_excel(request, user_id):
    usuario = get_object_or_404(User, id=user_id)
    perfil = _obtener_o_crear_perfil(usuario)
    sueldo = _leer_sueldo(perfil)
    asistencias = Asistencia.objects.filter(usuario=usuario).order_by('-fecha')
    grupos = ", ".join(g.name for g in usuario.groups.all()) or "Sin grupo"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Ficha_{usuario.username}"[:31]

    # Estilos corporativos Jumbo
    fill_jumbo = PatternFill(start_color="00843D", end_color="00843D", fill_type="solid")
    fill_sub = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")
    fill_zebra = PatternFill(start_color="F8F9FA", end_color="F8F9FA", fill_type="solid")
    font_titulo = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_subtitulo = Font(name="Calibri", size=11, bold=True, color="00843D")
    font_bold = Font(name="Calibri", size=11, bold=True, color="212529")
    font_normal = Font(name="Calibri", size=11, color="212529")
    borde_fino = Side(border_style="thin", color="CCCCCC")
    border = Border(left=borde_fino, right=borde_fino, top=borde_fino, bottom=borde_fino)

    # Banner Principal
    ws.merge_cells("A1:D1")
    ws["A1"] = "PORTAL JUMBO - FICHA DE TRABAJADOR"
    ws["A1"].font = font_titulo
    ws["A1"].fill = fill_jumbo
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:D2")
    ws["A2"] = f"Emitido el {timezone.now().strftime('%d/%m/%Y %H:%M')}"
    ws["A2"].font = Font(name="Calibri", size=9, italic=True, color="555555")
    ws["A2"].alignment = Alignment(horizontal="right", vertical="center")

    # Datos del Trabajador
    headers_emp = ["Usuario", "Correo Electrónico", "Rol / Grupo", "Sueldo Base"]
    for col, texto in enumerate(headers_emp, start=1):
        celda = ws.cell(row=4, column=col, value=texto)
        celda.font = font_header
        celda.fill = fill_jumbo
        celda.alignment = Alignment(horizontal="center", vertical="center")
        celda.border = border
    ws.row_dimensions[4].height = 22

    datos_emp = [usuario.username, usuario.email or "Sin correo", grupos, sueldo]
    for col, valor in enumerate(datos_emp, start=1):
        celda = ws.cell(row=5, column=col, value=valor)
        celda.font = font_bold if col in (1, 4) else font_normal
        celda.fill = fill_sub
        celda.border = border
        celda.alignment = Alignment(horizontal="center" if col != 2 else "left", vertical="center")
        if col == 4:
            celda.number_format = '"$"#,##0'
    ws.row_dimensions[5].height = 22

    # Historial de Asistencias
    ws.merge_cells("A7:D7")
    ws["A7"] = "HISTORIAL DE ASISTENCIAS"
    ws["A7"].font = font_subtitulo
    ws["A7"].alignment = Alignment(horizontal="left", vertical="center")

    headers_asist = ["Fecha", "Hora Entrada", "Hora Salida", "Estado"]
    for col, texto in enumerate(headers_asist, start=1):
        celda = ws.cell(row=8, column=col, value=texto)
        celda.font = font_header
        celda.fill = fill_jumbo
        celda.alignment = Alignment(horizontal="center", vertical="center")
        celda.border = border
    ws.row_dimensions[8].height = 22

    fila = 9
    if asistencias.exists():
        for idx, a in enumerate(asistencias):
            estado = "Completo" if (a.hora_entrada and a.hora_salida) else ("En turno" if a.hora_entrada else "Sin registro")
            valores = [
                a.fecha.strftime("%d/%m/%Y"),
                a.hora_entrada.strftime("%H:%M:%S") if a.hora_entrada else "-",
                a.hora_salida.strftime("%H:%M:%S") if a.hora_salida else "-",
                estado,
            ]
            for col, valor in enumerate(valores, start=1):
                celda = ws.cell(row=fila, column=col, value=valor)
                celda.font = font_normal
                celda.alignment = Alignment(horizontal="center", vertical="center")
                celda.border = border
                if idx % 2 == 1:
                    celda.fill = fill_zebra
            fila += 1
    else:
        ws.merge_cells(f"A{fila}:D{fila}")
        ws[f"A{fila}"] = "Sin registros de asistencia hasta la fecha."
        ws[f"A{fila}"].font = Font(name="Calibri", size=10, italic=True, color="777777")
        ws[f"A{fila}"].alignment = Alignment(horizontal="center", vertical="center")

    # Ancho de columnas cómodo
    anchos = {"A": 22, "B": 32, "C": 22, "D": 20}
    for col_letra, ancho in anchos.items():
        ws.column_dimensions[col_letra].width = ancho

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="trabajador_{usuario.username}.xlsx"'
    wb.save(response)
    return response


@login_required(login_url='login')
def exportar_trabajador_pdf(request, user_id):
    usuario = get_object_or_404(User, id=user_id)
    perfil = _obtener_o_crear_perfil(usuario)
    sueldo = _leer_sueldo(perfil)
    asistencias = Asistencia.objects.filter(usuario=usuario).order_by('-fecha')
    grupos = ", ".join(g.name for g in usuario.groups.all()) or "Sin grupo"

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="trabajador_{usuario.username}.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    ancho, alto = letter
    verde_jumbo = colors.HexColor("#00843D")
    verde_claro = colors.HexColor("#E8F5E9")
    gris_claro = colors.HexColor("#F4F6F9")
    texto_oscuro = colors.HexColor("#212529")

    # Encabezado Verde Jumbo
    p.setFillColor(verde_jumbo)
    p.rect(0, alto - 95, ancho, 95, fill=1, stroke=0)

    # Logo de Jumbo (si existe en static/, si no dibuja insignia corporativa)
    logo_path = _buscar_logo_jumbo()
    if logo_path:
        try:
            p.drawImage(logo_path, 40, alto - 80, width=65, height=65, preserveAspectRatio=True, mask='auto')
            x_titulo = 120
        except Exception:
            x_titulo = 45
    else:
        p.setFillColor(colors.white)
        p.roundRect(40, alto - 75, 65, 50, 8, fill=1, stroke=0)
        p.setFillColor(verde_jumbo)
        p.setFont("Helvetica-Bold", 13)
        p.drawCentredString(72.5, alto - 55, "JUMBO")
        x_titulo = 120

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(x_titulo, alto - 48, "FICHA DE TRABAJADOR")
    p.setFont("Helvetica", 10)
    p.drawString(x_titulo, alto - 66, f"Portal de Gestión Bodega Jumbo  |  Emitido: {timezone.now().strftime('%d/%m/%Y %H:%M')}")

    # Tarjeta de Datos Personales
    y = alto - 130
    p.setFillColor(verde_claro)
    p.roundRect(40, y - 95, ancho - 80, 105, 8, fill=1, stroke=0)

    p.setFillColor(verde_jumbo)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(55, y - 15, "INFORMACIÓN DEL COLABORADOR")

    p.setFillColor(texto_oscuro)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(55, y - 38, "Usuario:")
    p.drawString(55, y - 58, "Correo Electrónico:")
    p.drawString(55, y - 78, "Rol / Grupo:")
    p.drawString(330, y - 38, "Sueldo Base:")

    p.setFont("Helvetica", 11)
    p.drawString(175, y - 38, str(usuario.username))
    p.drawString(175, y - 58, str(usuario.email or "Sin correo"))
    p.drawString(175, y - 78, grupos)
    p.setFillColor(verde_jumbo)
    p.setFont("Helvetica-Bold", 13)
    p.drawString(415, y - 38, f"${sueldo:,.0f}".replace(",", "."))

    # Título tabla de asistencias
    y -= 130
    p.setFillColor(verde_jumbo)
    p.setFont("Helvetica-Bold", 13)
    p.drawString(40, y, "HISTORIAL DE ASISTENCIAS")
    y -= 25

    # Cabecera de tabla
    def dibujar_cabecera_tabla(pos_y):
        p.setFillColor(verde_jumbo)
        p.rect(40, pos_y - 5, ancho - 80, 22, fill=1, stroke=0)
        p.setFillColor(colors.white)
        p.setFont("Helvetica-Bold", 10)
        p.drawString(55, pos_y + 2, "Fecha")
        p.drawString(185, pos_y + 2, "Hora Entrada")
        p.drawString(320, pos_y + 2, "Hora Salida")
        p.drawString(450, pos_y + 2, "Estado")
        return pos_y - 24

    y = dibujar_cabecera_tabla(y)

    if asistencias.exists():
        for idx, a in enumerate(asistencias):
            if y < 70:
                p.showPage()
                y = alto - 60
                y = dibujar_cabecera_tabla(y)

            if idx % 2 == 1:
                p.setFillColor(gris_claro)
                p.rect(40, y - 5, ancho - 80, 20, fill=1, stroke=0)

            estado = "Completo" if (a.hora_entrada and a.hora_salida) else ("En turno" if a.hora_entrada else "Sin registro")
            p.setFillColor(texto_oscuro)
            p.setFont("Helvetica", 10)
            p.drawString(55, y + 1, a.fecha.strftime("%d/%m/%Y"))
            p.drawString(185, y + 1, a.hora_entrada.strftime("%H:%M:%S") if a.hora_entrada else "-")
            p.drawString(320, y + 1, a.hora_salida.strftime("%H:%M:%S") if a.hora_salida else "-")
            p.drawString(450, y + 1, estado)
            y -= 20
    else:
        p.setFillColor(colors.grey)
        p.setFont("Helvetica-Oblique", 10)
        p.drawString(55, y, "Sin registros de asistencia hasta la fecha.")

    # Pie de página
    p.setFillColor(colors.grey)
    p.setFont("Helvetica", 8)
    p.drawCentredString(ancho / 2, 30, "Documento generado automáticamente por Portal Jumbo Bodega")

    p.showPage()
    p.save()
    return response