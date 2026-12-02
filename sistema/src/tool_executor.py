from django.core.exceptions import ValidationError

from sistema.src.tools.tool import Tool
from sistema.src.tools.ping_tool import PingTool
from sistema.src.tools.diagnostico_tool import DiagnosticoTool
from sistema.src.tools.flush_dns_tool import FlushDNSTool
from sistema.src.tools.restart_spooler_tool import RestartSpoolerTool


class AutorizacionRequerida(Exception):

    def __init__(self, autorizacion):

        self.autorizacion = autorizacion

        super().__init__(
            "La herramienta requiere autorización."
        )


class ToolExecutor:

    def __init__(self):

        tools = [
            PingTool(),
            DiagnosticoTool(),
            FlushDNSTool(),
            RestartSpoolerTool(),
        ]

        self.herramientas = {
            tool.nombre: tool
            for tool in tools
        }

        self.ejecuciones_realizadas = 0
        self.solicitar_autorizacion = None

    def ejecutar(self, nombre_herramienta, maquina):

        herramienta = self.herramientas.get(
            nombre_herramienta
        )

        if not herramienta:

            return "Herramienta no encontrada."

        if herramienta.nivel_riesgo not in (
            Tool.RIESGO_BAJO,
            Tool.RIESGO_MEDIO,
            Tool.RIESGO_ALTO
        ):

            return (
                "La herramienta no tiene un nivel "
                "de riesgo válido."
            )

        if herramienta.nivel_riesgo != Tool.RIESGO_BAJO:

            if self.solicitar_autorizacion is None:

                return (
                    "La herramienta requiere autorización "
                    "del técnico antes de ejecutarse."
                )

            try:

                autorizacion = self.solicitar_autorizacion(
                    nombre_herramienta
                )

            except ValidationError as error:

                return " ".join(error.messages)

            raise AutorizacionRequerida(autorizacion)

        self.ejecuciones_realizadas += 1

        return herramienta.ejecutar(maquina)

    def obtener_herramientas(self):

        return list(self.herramientas.values())