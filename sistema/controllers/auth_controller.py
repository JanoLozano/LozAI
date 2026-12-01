from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.views.decorators.http import require_POST
from sistema.models import Usuario
from django.db import IntegrityError
from django.middleware.csrf import rotate_token

def verificar_password(usuario, password):
    return check_password(password, usuario.password)

def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        if not email or not password:
            return render(request, "login.html", {
                "error": "Todos los campos son obligatorios."
            })

        usuario = Usuario.objects.filter(
            email__iexact=email,
            activo=True
        ).first()

        if usuario is None:
            make_password(password)

        elif verificar_password(usuario, password):
            request.session.flush()
            rotate_token(request)

            request.session["usuario_id"] = usuario.id
            request.session["usuario_nombre"] = usuario.nombre
            request.session["usuario_rol"] = usuario.role

            return redirect("dashboard")

        return render(request, "login.html", {
            "error": "Email o contraseña incorrectos."
        })

    return render(request, "login.html")

@require_POST
def logout_view(request):
    request.session.flush()
    return redirect("login")

def register_view(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        confirmar = request.POST.get("confirmar_password", "")

        if not all([nombre, email, password, confirmar]):
            return render(request, "register.html", {
                "error": "Todos los campos son obligatorios."
            })

        if len(nombre) > 100:
            return render(request, "register.html", {
                "error": "El nombre no puede superar los 100 caracteres."
            })

        if len(email) > 254:
            return render(request, "register.html", {
                "error": "El correo electrónico es demasiado largo."
            })

        if password != confirmar:
            return render(request, "register.html", {
                "error": "Las contraseñas no coinciden."
            })

        usuario = Usuario(
            nombre=nombre,
            email=email,
            role="usuario",
            activo=True
        )

        try:
            validate_email(email)
            validate_password(password, user=usuario)
        except ValidationError as error:
            return render(request, "register.html", {
                "error": " ".join(error.messages)
            })

        if Usuario.objects.filter(email__iexact=email).exists():
            return render(request, "register.html", {
                "error": "Ya existe un usuario con ese correo."
            })

        usuario.password = make_password(password)

        try:
            usuario.save(force_insert=True)
        except IntegrityError:
            return render(request, "register.html", {
                "error": "No se pudo registrar el usuario."
            })

        return redirect("login")

    return render(request, "register.html")