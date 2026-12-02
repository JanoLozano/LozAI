from .tool import Tool
from .accion_remota_tool import AccionRemotaTool


class RestartSpoolerTool(AccionRemotaTool):

    nombre = "restart_spooler"

    descripcion = (
        "Reinicia el servicio de impresión de Windows en la máquina "
        "remota. Utilizar cuando el técnico solicite reiniciarlo. "
        "Puede interrumpir trabajos de impresión en curso. "
        "Requiere autorización del técnico antes de ejecutarse."
    )

    nivel_riesgo = Tool.RIESGO_ALTO