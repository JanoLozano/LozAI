from .tool import Tool
from .accion_remota_tool import AccionRemotaTool


class FlushDNSTool(AccionRemotaTool):

    nombre = "flush_dns"

    descripcion = (
        "Limpia la caché DNS de Windows en la máquina remota. "
        "Utilizar cuando el técnico solicite limpiar la caché DNS. "
        "Requiere autorización del técnico antes de ejecutarse."
    )

    nivel_riesgo = Tool.RIESGO_MEDIO