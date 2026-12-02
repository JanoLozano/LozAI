from datetime import timedelta

from django.db import models
from django.utils import timezone

from .sesion import Sesion

def calcular_vencimiento():
    return timezone.now() + timedelta(minutes=5)

class AutorizacionAccion(models.Model):

    NIVELES_RIESGO = [
        ("medio", "Medio"),
        ("alto", "Alto"),
    ]

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("ejecutando", "Ejecutando"),
        ("ejecutada", "Ejecutada"),
        ("cancelada", "Cancelada"),
        ("vencida", "Vencida"),
        ("fallida", "Fallida"),
    ]

    sesion = models.ForeignKey(
        Sesion,
        on_delete=models.PROTECT
    )

    herramienta = models.CharField(
        max_length=100
    )

    nivel_riesgo = models.CharField(
        max_length=10,
        choices=NIVELES_RIESGO
    )

    huella_maquina = models.CharField(
        max_length=64
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="pendiente"
    )

    fecha_solicitud = models.DateTimeField(
        auto_now_add=True
    )

    fecha_vencimiento = models.DateTimeField(
        default=calcular_vencimiento
    )

    fecha_resolucion = models.DateTimeField(
        null=True,
        blank=True
    )

    resultado = models.TextField(
        blank=True,
        default=""
    )

    def __str__(self):
        return f"{self.herramienta} - {self.estado}"

    class Meta:
        db_table = "autorizacion_accion"