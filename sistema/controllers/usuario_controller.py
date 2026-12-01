from django.shortcuts import render, redirect, get_object_or_404
from sistema.models import Usuario
from sistema.src.autorizacion import validar_roles
from django.views.decorators.http import require_POST
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import IntegrityError

def listar_usuarios(request):
    redireccion = validar_roles(request, ["admin"])
    if redireccion:
        return redireccion

    usuarios = Usuario.objects.all().order_by('nombre')

    return render(request, 'admin/usuarios.html', {
        'usuarios': usuarios
    })


def editar_usuario(request, usuario_id):
    redireccion = validar_roles(request, ["admin"])

    if redireccion is not None:
        return redireccion

    usuario = get_object_or_404(Usuario, id=usuario_id)
    template = "admin/usuarios.html"

    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        email = request.POST.get("email", "").strip().lower()
        role = request.POST.get("role", "").strip()

        def mostrar_error(mensaje):
            return render(request, template, {
                "usuario": usuario,
                "error": mensaje
            })

        if not nombre or not email or not role:
            return mostrar_error("Todos los campos son obligatorios.")

        if len(nombre) > 100:
            return mostrar_error(
                "El nombre no puede superar los 100 caracteres."
            )

        if len(email) > 254:
            return mostrar_error(
                "El correo electrónico es demasiado largo."
            )

        try:
            validate_email(email)
        except ValidationError:
            return mostrar_error(
                "Ingresá un correo electrónico válido."
            )

        roles_validos = [rol[0] for rol in Usuario.ROLES]

        if role not in roles_validos:
            return mostrar_error(
                "El rol seleccionado no es válido."
            )

        if Usuario.objects.filter(
            email__iexact=email
        ).exclude(id=usuario.id).exists():
            return mostrar_error(
                "El correo electrónico ya está registrado."
            )

        if (
            usuario.id == request.session.get("usuario_id")
            and role != "admin"
        ):
            return mostrar_error(
                "No podés quitarte tu propio rol de administrador."
            )

        try:
            Usuario.objects.filter(id=usuario.id).update(
                nombre=nombre,
                email=email,
                role=role
            )
        except IntegrityError:
            return mostrar_error(
                "No se pudieron guardar los cambios. "
                "Verificá que el correo no esté duplicado."
            )

        return redirect("listar_usuarios")

    return render(request, template, {
        "usuario": usuario
    })


@require_POST
def cambiar_estado_usuario(request, usuario_id):
    redireccion = validar_roles(request, ["admin"])

    if redireccion is not None:
        return redireccion

    usuario = get_object_or_404(Usuario, id=usuario_id)

    # Impedir que el administrador desactive su propia cuenta.
    if usuario.id == request.session.get("usuario_id"):
        return redirect("listar_usuarios")

    usuario.activo = not usuario.activo
    usuario.save(update_fields=["activo"])

    return redirect("listar_usuarios")

