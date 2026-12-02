from sistema.src.tools.tool import Tool
from sistema.src.tools.ping_tool import PingTool
from sistema.src.tools.diagnostico_tool import DiagnosticoTool


class ToolExecutor:

    def __init__(self):

        tools = [
            PingTool(),
            DiagnosticoTool(),
        ]

        self.herramientas = {
            tool.nombre: tool
            for tool in tools
        }

        self.ejecuciones_realizadas = 0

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
            return (
                "La herramienta requiere autorización "
                "del técnico antes de ejecutarse."
            )

        self.ejecuciones_realizadas += 1

        return herramienta.ejecutar(maquina)

    def obtener_herramientas(self):

        return list(self.herramientas.values())