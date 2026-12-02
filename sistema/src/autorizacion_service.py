import hashlib
import json

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import PermissionDenied, ValidationError

from sistema.models import (
    AutorizacionAccion,
    Maquina,
    Sesion,
    Usuario
)

from sistema.src.tool_executor import ToolExecutor
from sistema.src.tools.tool import Tool

class AutorizacionService:

    def __init__(self, executor=None):

        self.executor = (
            executor if executor is not None
            else ToolExecutor()
        )

    def calcular_huella(self, maquina):

        datos = json.dumps([
            str(maquina.ip),
            maquina.token_agente_cifrado,
            maquina.certificado_agente
        ])

        return hashlib.sha256(
            datos.encode("utf-8")
        ).hexdigest()

    def obtener_contexto(
        self,
        sesion_id,
        maquina_id,
        tecnico_id
    ):

        maquina = Maquina.objects.select_for_update().filter(
            id=maquina_id,
            activo=True
        ).first()

        tecnico = Usuario.objects.select_for_update().filter(
            id=tecnico_id,
            activo=True,
            role="tecnico"
        ).first()

        if maquina is None or tecnico is None:

            raise PermissionDenied(
                "No se permite realizar esta operación."
            )

        sesion = Sesion.objects.select_for_update().filter(
            id=sesion_id,
            usuario_id=tecnico_id,
            maquina_id=maquina_id,
            fecha_fin__isnull=True
        ).first()

        if sesion is None:

            raise PermissionDenied(
                "La sesión no es válida o está cerrada."
            )

        return maquina, sesion

    @transaction.atomic
    def solicitar(
        self,
        sesion_id,
        maquina_id,
        tecnico_id,
        nombre_herramienta
    ):

        maquina, sesion = self.obtener_contexto(
            sesion_id,
            maquina_id,
            tecnico_id
        )

        herramienta = self.executor.herramientas.get(
            nombre_herramienta
        )

        if herramienta is None:

            raise ValidationError(
                "La herramienta no existe."
            )

        if herramienta.nivel_riesgo not in (
            Tool.RIESGO_MEDIO,
            Tool.RIESGO_ALTO
        ):

            raise ValidationError(
                "La herramienta no admite autorización."
            )

        ahora = timezone.now()
        huella = self.calcular_huella(maquina)

        AutorizacionAccion.objects.filter(
            sesion=sesion,
            estado="pendiente",
            fecha_vencimiento__lte=ahora
        ).update(
            estado="vencida",
            fecha_resolucion=ahora
        )

        existente = AutorizacionAccion.objects.filter(
            sesion=sesion,
            estado__in=["pendiente", "ejecutando"]
        ).first()

        if existente:

            if (
                existente.estado == "pendiente"
                and existente.herramienta == nombre_herramienta
                and existente.huella_maquina == huella
                and existente.nivel_riesgo == herramienta.nivel_riesgo
            ):
                return existente

            raise ValidationError(
                "Ya existe una operación pendiente o en ejecución."
            )

        return AutorizacionAccion.objects.create(
            sesion=sesion,
            herramienta=nombre_herramienta,
            nivel_riesgo=herramienta.nivel_riesgo,
            huella_maquina=huella
        )

    def resolver(
        self,
        autorizacion_id,
        sesion_id,
        maquina_id,
        tecnico_id,
        confirmar
    ):

        if type(confirmar) is not bool:

            raise ValidationError(
                "La decisión de autorización no es válida."
            )

        with transaction.atomic():

            maquina, sesion = self.obtener_contexto(
                sesion_id,
                maquina_id,
                tecnico_id
            )

            autorizacion = (
                AutorizacionAccion.objects
                .select_for_update()
                .filter(
                    id=autorizacion_id,
                    sesion=sesion
                )
                .first()
            )

            if autorizacion is None:

                raise PermissionDenied(
                    "La autorización no pertenece a esta sesión."
                )

            if autorizacion.estado != "pendiente":

                raise ValidationError(
                    "La autorización ya fue resuelta."
                )

            ahora = timezone.now()

            if ahora >= autorizacion.fecha_vencimiento:

                autorizacion.estado = "vencida"
                autorizacion.fecha_resolucion = ahora
                autorizacion.save()

                return autorizacion

            if not confirmar:

                autorizacion.estado = "cancelada"
                autorizacion.fecha_resolucion = ahora
                autorizacion.save()

                return autorizacion

            if (
                autorizacion.huella_maquina
                != self.calcular_huella(maquina)
            ):

                autorizacion.estado = "cancelada"
                autorizacion.fecha_resolucion = ahora
                autorizacion.resultado = (
                    "La configuración de la máquina fue modificada."
                )

                autorizacion.save()

                return autorizacion

            herramienta = self.executor.herramientas.get(
                autorizacion.herramienta
            )

            if (
                herramienta is None
                or herramienta.nivel_riesgo != autorizacion.nivel_riesgo
                or herramienta.nivel_riesgo not in (
                    Tool.RIESGO_MEDIO,
                    Tool.RIESGO_ALTO
                )
            ):

                autorizacion.estado = "cancelada"
                autorizacion.fecha_resolucion = ahora
                autorizacion.resultado = (
                    "La herramienta ya no está autorizada."
                )

                autorizacion.save()

                return autorizacion

            autorizacion.estado = "ejecutando"
            autorizacion.save(update_fields=["estado"])

        try:

            exito, detalle = herramienta.ejecutar(maquina)

            if type(exito) is not bool or not isinstance(detalle, str):

                raise ValueError(
                    "Resultado de ejecución inválido."
                )

        except Exception:

            exito = False
            detalle = (
                "No se pudo confirmar el resultado de la operación. "
                "Verificá el equipo antes de volver a intentarlo."
            )

        return self.finalizar(
            autorizacion,
            exito,
            detalle
        )

    def finalizar(self, autorizacion, exito, detalle):

        AutorizacionAccion.objects.filter(
            id=autorizacion.id,
            estado="ejecutando"
        ).update(
            estado="ejecutada" if exito else "fallida",
            resultado=detalle,
            fecha_resolucion=timezone.now()
        )

        autorizacion.refresh_from_db()

        return autorizacion