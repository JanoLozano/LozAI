from django.http import JsonResponse, Http404
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db import transaction

from sistema.models import (
    Maquina,
    Sesion,
    MensajeSesion,
    Usuario,
    AutorizacionAccion
)

from sistema.src.lozai_service import LozAIService
from sistema.src.autorizacion_service import AutorizacionService
from sistema.src.autorizacion import requiere_roles

@transaction.atomic
def obtener_contexto_chat(request, maquina_id):

    maquina = get_object_or_404(
        Maquina.objects.select_for_update(),
        id=maquina_id,
        activo=True
    )

    usuario = get_object_or_404(
        Usuario,
        id=request.session.get("usuario_id"),
        activo=True
    )

    sesion, _ = Sesion.objects.get_or_create(
        usuario=usuario,
        maquina=maquina,
        fecha_fin=None
    )

    return maquina, usuario, sesion


@requiere_roles(["tecnico"])
def chat_lozai(request, maquina_id):

    with transaction.atomic():

        maquina = get_object_or_404(
            Maquina.objects.select_for_update(),
            id=maquina_id
        )

        if not maquina.activo:

            messages.warning(
                request,
                f"La máquina '{maquina.nombre}' está deshabilitada. "
                "No es posible acceder a su chat."
            )

            return redirect("listar_maquinas")

        maquina, usuario, sesion = obtener_contexto_chat(
            request,
            maquina_id
        )

    mensajes = MensajeSesion.objects.filter(
        sesion=sesion
    ).order_by("fecha", "id")

    autorizacion_pendiente = AutorizacionAccion.objects.filter(
        sesion=sesion,
        estado="pendiente",
        fecha_vencimiento__gt=timezone.now()
    ).first()

    return render(
        request,
        "tecnico/chat.html",
        {
            "maquina": maquina,
            "sesion": sesion,
            "mensajes": mensajes,
            "autorizacion_pendiente": autorizacion_pendiente
        }
    )


@requiere_roles(["tecnico"])
def enviar_mensaje_lozai(request, maquina_id):

    if request.method != "POST":

        return JsonResponse(
            {"error": "Método no permitido."},
            status=405
        )

    mensaje = request.POST.get("mensaje", "").strip()

    if not mensaje:

        return JsonResponse(
            {"error": "El mensaje está vacío."},
            status=400
        )

    with transaction.atomic():

        maquina = get_object_or_404(
            Maquina.objects.select_for_update(),
            id=maquina_id
        )

        if not maquina.activo:

            return JsonResponse(
                {"error": "La máquina está deshabilitada."},
                status=403
            )

        maquina, usuario, sesion = obtener_contexto_chat(
            request,
            maquina_id
        )

        mensajes_anteriores = list(
            MensajeSesion.objects.filter(
                sesion=sesion
            ).order_by("-fecha", "-id")[:12]
        )

        mensajes_anteriores.reverse()

        historial = [
            {
                "role": "user" if item.emisor == "tecnico" else "assistant",
                "content": item.contenido
            }
            for item in mensajes_anteriores
        ]

        MensajeSesion.objects.create(
            sesion=sesion,
            emisor="tecnico",
            contenido=mensaje
        )

    try:

        service = LozAIService()

        respuesta = service.responder(
            maquina=maquina,
            mensaje=mensaje,
            historial=historial,
            sesion_id=sesion.id,
            tecnico_id=usuario.id
        )

        if not respuesta or not respuesta.strip():

            raise ValueError(
                "Respuesta vacía de LozAI."
            )

    except Exception as e:

        print(f"[LozAI ERROR] {type(e).__name__}: {e}")

        return JsonResponse(
            {
                "error": "Ocurrió un error al procesar la consulta."
            },
            status=503
        )

    with transaction.atomic():

        maquina_actual = Maquina.objects.select_for_update().get(
            id=maquina_id
        )

        sesion_actual = Sesion.objects.select_for_update().get(
            id=sesion.id
        )

        if (
            not maquina_actual.activo
            or sesion_actual.fecha_fin is not None
        ):

            return JsonResponse(
                {
                    "error": (
                        "La sesión fue finalizada mientras LozAI "
                        "procesaba la consulta."
                    )
                },
                status=409
            )

        mensaje_lozai = MensajeSesion.objects.create(
            sesion=sesion_actual,
            emisor="lozai",
            contenido=respuesta
        )

    autorizacion = service.autorizacion_pendiente

    datos_autorizacion = None

    if autorizacion is not None:

        datos_autorizacion = {
            "id": autorizacion.id,
            "herramienta": autorizacion.herramienta,
            "nivel_riesgo": autorizacion.nivel_riesgo,
            "estado": autorizacion.estado,
            "vencimiento": (
                autorizacion.fecha_vencimiento.isoformat()
            )
        }

    return JsonResponse({
        "respuesta": mensaje_lozai.contenido,
        "fecha": mensaje_lozai.fecha.strftime("%d/%m/%Y %H:%M"),
        "proveedor": service.ultimo_proveedor,
        "autorizacion": datos_autorizacion
    })


@requiere_roles(["tecnico"])
@require_POST
def cerrar_sesion_lozai(request, maquina_id):

    with transaction.atomic():

        maquina = get_object_or_404(
            Maquina.objects.select_for_update(),
            id=maquina_id
        )

        sesiones = list(
            Sesion.objects.select_for_update().filter(
                usuario_id=request.session.get("usuario_id"),
                maquina=maquina,
                fecha_fin__isnull=True
            ).order_by("id")
        )

        if sesiones:

            fecha_cierre = timezone.now()

            Sesion.objects.filter(
                id__in=[sesion.id for sesion in sesiones]
            ).update(
                fecha_fin=fecha_cierre
            )

    messages.success(
        request,
        "La sesión de LozAI se cerró correctamente."
    )

    return redirect("listar_maquinas")


@requiere_roles(["tecnico"])
def historial_sesiones_lozai(request, maquina_id):

    maquina = get_object_or_404(
        Maquina,
        id=maquina_id
    )

    tecnico_id = request.session.get("usuario_id")

    sesiones = Sesion.objects.filter(
        usuario_id=tecnico_id,
        maquina=maquina,
        fecha_fin__isnull=False
    ).order_by("-fecha_inicio")

    sesion_seleccionada = None
    mensajes = MensajeSesion.objects.none()

    sesion_id = request.GET.get("sesion")

    if sesion_id:

        try:

            sesion_id = int(sesion_id)

        except ValueError:

            raise Http404("La sesión no es válida.")

        sesion_seleccionada = get_object_or_404(
            sesiones,
            id=sesion_id
        )

        mensajes = MensajeSesion.objects.filter(
            sesion=sesion_seleccionada
        ).order_by("fecha", "id")

    return render(
        request,
        "tecnico/historial_chat.html",
        {
            "maquina": maquina,
            "sesiones": sesiones,
            "sesion_seleccionada": sesion_seleccionada,
            "mensajes": mensajes
        }
    )


@requiere_roles(["tecnico"])
@require_POST
def resolver_autorizacion_lozai(
    request,
    maquina_id,
    autorizacion_id
):

    decision = request.POST.get("decision")

    if decision not in ("confirmar", "cancelar"):

        return JsonResponse({
            "error": "La decisión no es válida."
        }, status=400)

    tecnico_id = request.session.get("usuario_id")

    autorizacion = AutorizacionAccion.objects.filter(
        id=autorizacion_id,
        sesion__usuario_id=tecnico_id,
        sesion__maquina_id=maquina_id
    ).first()

    if autorizacion is None:

        return JsonResponse({
            "error": "Autorización no encontrada."
        }, status=404)

    servicio = AutorizacionService()

    try:

        resultado = servicio.resolver(
            autorizacion_id=autorizacion.id,
            sesion_id=autorizacion.sesion_id,
            maquina_id=maquina_id,
            tecnico_id=tecnico_id,
            confirmar=(decision == "confirmar")
        )

    except PermissionDenied:

        return JsonResponse({
            "error": "No estás autorizado para esta operación."
        }, status=403)

    except ValidationError as error:

        return JsonResponse({
            "error": " ".join(error.messages)
        }, status=409)

    mensajes = {
        "ejecutada": "La operación se ejecutó correctamente.",
        "cancelada": "La operación fue cancelada.",
        "vencida": "La autorización ha vencido.",
        "fallida": "No se pudo completar la operación."
    }

    mensaje = mensajes.get(
        resultado.estado,
        "La autorización fue procesada."
    )

    if resultado.resultado:

        mensaje += f"\n{resultado.resultado}"

    mensaje_lozai = MensajeSesion.objects.create(
        sesion_id=resultado.sesion_id,
        emisor="lozai",
        contenido=mensaje
    )

    return JsonResponse({
        "id": resultado.id,
        "estado": resultado.estado,
        "respuesta": mensaje_lozai.contenido,
        "fecha": mensaje_lozai.fecha.strftime("%d/%m/%Y %H:%M")
    })
