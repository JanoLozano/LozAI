import re
import ipaddress

from django.shortcuts import render, get_object_or_404, redirect
from django.db import IntegrityError, transaction
from django.views.decorators.http import require_POST
from django.core.validators import validate_ipv46_address
from django.core.exceptions import ValidationError
from django.utils import timezone

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from sistema.models import Maquina, Sesion
from sistema.src.autorizacion import validar_roles


# Configurar credenciales del agente

def configurar_agente(maquina, ip, token, certificado):

    if not token and not certificado:

        if maquina.pk and maquina.certificado_agente:

            if ipaddress.ip_address(ip) != ipaddress.ip_address(maquina.ip):
                raise ValidationError(
                    "Si cambia la IP, ingresá las credenciales del agente."
                )

        return

    if not token or not certificado:
        raise ValidationError(
            "Ingresá el token y el certificado del agente."
        )

    if not re.fullmatch(r"[0-9a-f]{64}", token):
        raise ValidationError("El token no es válido.")

    if len(certificado) > 10000 or not re.fullmatch(
        r"-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----",
        certificado
    ):
        raise ValidationError(
            "El formato del certificado no es válido."
        )

    try:

        cert = x509.load_pem_x509_certificate(
            certificado.encode("utf-8")
        )

        extension = cert.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        )

        ips = extension.value.get_values_for_type(
            x509.IPAddress
        )

    except (ValueError, x509.ExtensionNotFound):

        raise ValidationError(
            "El certificado no es válido."
        )

    if ipaddress.ip_address(ip) not in ips:

        raise ValidationError(
            "El certificado no corresponde a la IP de la máquina."
        )

    ahora = timezone.now()

    if not cert.not_valid_before_utc <= ahora <= cert.not_valid_after_utc:

        raise ValidationError(
            "El certificado está vencido o todavía no es válido."
        )

    try:

        maquina.guardar_token_agente(token)

    except (KeyError, ValueError):

        raise ValidationError(
            "El cifrado del servidor no está configurado correctamente."
        )

    maquina.certificado_agente = cert.public_bytes(
        serialization.Encoding.PEM
    ).decode("utf-8")


# Listar máquinas

def listar_maquinas(request):

    redireccion = validar_roles(request, ["tecnico"])

    if redireccion:
        return redireccion

    maquinas = Maquina.objects.all()

    return render(request, "tecnico/maquinas.html", {
        "maquinas": maquinas
    })


# Chat con máquina

def chat_maquina(request, maquina_id):

    redireccion = validar_roles(request, ["tecnico"])

    if redireccion:
        return redireccion

    maquina = get_object_or_404(Maquina, id=maquina_id)

    return render(request, "tecnico/chat.html", {
        "maquina": maquina
    })


# Crear máquina

def crear_maquina(request):

    redireccion = validar_roles(request, ["tecnico"])

    if redireccion is not None:
        return redireccion

    template = "tecnico/maquinas.html"

    if request.method == "POST":

        nombre = request.POST.get("nombre", "").strip()
        ip = request.POST.get("ip", "").strip()
        estado = request.POST.get("estado", "activa").strip()

        token = request.POST.get("token_agente", "").strip()
        certificado = request.POST.get("certificado_agente", "").strip()

        if not nombre or not ip:
            return render(request, template, {
                "error": "El nombre y la IP son obligatorios."
            })

        if len(nombre) > 100:
            return render(request, template, {
                "error": "El nombre no puede superar los 100 caracteres."
            })

        try:
            validate_ipv46_address(ip)
            ip = str(ipaddress.ip_address(ip))

        except ValidationError:
            return render(request, template, {
                "error": "Ingresá una dirección IP válida."
            })

        if estado not in [valor for valor, etiqueta in Maquina.ESTADOS]:
            return render(request, template, {
                "error": "El estado seleccionado no es válido."
            })

        if Maquina.objects.filter(nombre=nombre).exists():
            return render(request, template, {
                "error": "El nombre de la máquina ya existe."
            })

        if Maquina.objects.filter(ip=ip).exists():
            return render(request, template, {
                "error": "La dirección IP ya está registrada."
            })

        maquina = Maquina(
            nombre=nombre,
            ip=ip,
            estado=estado
        )

        try:

            configurar_agente(
                maquina, ip, token, certificado
            )

            maquina.save()

        except ValidationError as error:

            return render(request, template, {
                "error": error.messages[0]
            })

        except IntegrityError:

            return render(request, template, {
                "error": "Ya existe una máquina con ese nombre o IP."
            })

        return redirect("listar_maquinas")

    return render(request, template)


# Editar máquina

def editar_maquina(request, maquina_id):

    redireccion = validar_roles(request, ["tecnico"])

    if redireccion is not None:
        return redireccion

    maquina = get_object_or_404(Maquina, id=maquina_id)

    template = "tecnico/maquinas.html"

    if request.method == "POST":

        nombre = request.POST.get("nombre", "").strip()
        ip = request.POST.get("ip", "").strip()
        estado = request.POST.get("estado", "").strip()

        token = request.POST.get("token_agente", "").strip()
        certificado = request.POST.get("certificado_agente", "").strip()

        contexto = {
            "maquina": maquina
        }

        if not nombre or not ip:

            contexto["error"] = "El nombre y la IP son obligatorios."

            return render(request, template, contexto)

        if len(nombre) > 100:

            contexto["error"] = "El nombre no puede superar los 100 caracteres."

            return render(request, template, contexto)

        try:
            validate_ipv46_address(ip)
            ip = str(ipaddress.ip_address(ip))

        except ValidationError:

            contexto["error"] = "Ingresá una dirección IP válida."

            return render(request, template, contexto)

        if estado not in [valor for valor, etiqueta in Maquina.ESTADOS]:

            contexto["error"] = "El estado seleccionado no es válido."

            return render(request, template, contexto)

        if Maquina.objects.filter(
            nombre=nombre
        ).exclude(id=maquina.id).exists():

            contexto["error"] = "El nombre de la máquina ya existe."

            return render(request, template, contexto)

        if Maquina.objects.filter(
            ip=ip
        ).exclude(id=maquina.id).exists():

            contexto["error"] = "La dirección IP ya está registrada."

            return render(request, template, contexto)

        try:

            configurar_agente(
                maquina, ip, token, certificado
            )

            maquina.nombre = nombre
            maquina.ip = ip
            maquina.estado = estado

            campos = ["nombre", "ip", "estado"]

            if token and certificado:

                campos.extend([
                    "token_agente_cifrado",
                    "certificado_agente"
                ])

            maquina.save(update_fields=campos)

        except ValidationError as error:

            contexto["error"] = error.messages[0]

            return render(request, template, contexto)

        except IntegrityError:

            maquina.refresh_from_db()

            contexto["error"] = (
                "Ya existe una máquina con ese nombre o IP."
            )

            return render(request, template, contexto)

        return redirect("listar_maquinas")

    return render(request, template, {
        "maquina": maquina
    })


# Activar o desactivar máquina

@require_POST
def eliminar_maquina(request, maquina_id):

    redireccion = validar_roles(request, ["tecnico"])

    if redireccion is not None:
        return redireccion

    with transaction.atomic():

        maquina = get_object_or_404(
            Maquina.objects.select_for_update(),
            id=maquina_id
        )

        maquina.activo = not maquina.activo

        maquina.save(update_fields=["activo"])

        if not maquina.activo:

            Sesion.objects.filter(
                maquina=maquina,
                fecha_fin__isnull=True
            ).update(
                fecha_fin=timezone.now()
            )

    return redirect("listar_maquinas")