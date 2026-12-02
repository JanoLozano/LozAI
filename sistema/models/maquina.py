import os
from django.db import models
from cryptography.fernet import Fernet


class Maquina(models.Model):

    ESTADOS = [
        ('activa', 'Activa'),
        ('inactiva', 'Inactiva'),
    ]

    nombre = models.CharField(max_length=100, unique=True)
    ip = models.GenericIPAddressField(unique=True)
    estado = models.CharField(
        max_length=10,
        choices=ESTADOS,
        default='activa'
    )

    ultima_revision = models.DateTimeField(null=True, blank=True)
    activo = models.BooleanField(default=True)

    token_agente_cifrado = models.TextField(blank=True, default="")
    certificado_agente = models.TextField(blank=True, default="")

    def guardar_token_agente(self, token):

        cifrador = Fernet(
            os.environ["LOZAI_AGENT_ENCRYPTION_KEY"].encode("utf-8")
        )

        self.token_agente_cifrado = cifrador.encrypt(
            token.encode("utf-8")
        ).decode("utf-8")

    def obtener_token_agente(self):

        if not self.token_agente_cifrado:
            return ""

        cifrador = Fernet(
            os.environ["LOZAI_AGENT_ENCRYPTION_KEY"].encode("utf-8")
        )

        return cifrador.decrypt(
            self.token_agente_cifrado.encode("utf-8")
        ).decode("utf-8")

    def __str__(self):
        return f"{self.nombre} - {self.ip}"

    class Meta:
        db_table = 'maquina'