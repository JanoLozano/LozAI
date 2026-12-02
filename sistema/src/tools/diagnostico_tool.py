import ssl
import json
import ipaddress
from http.client import HTTPSConnection, HTTPException
from cryptography.fernet import InvalidToken
from .tool import Tool

class DiagnosticoTool(Tool):

    nombre = "diagnostico"

    descripcion = (
        "Obtiene información de rendimiento de la máquina "
        "remota mediante LozAI Agent."
    )

    nivel_riesgo = Tool.RIESGO_BAJO
    
    def ejecutar(self, maquina):

        if not maquina.activo:
            return "La máquina está deshabilitada."

        if not maquina.token_agente_cifrado or not maquina.certificado_agente:
            return "La máquina no tiene un agente configurado."

        try:

            token = maquina.obtener_token_agente()

            ip = str(ipaddress.ip_address(maquina.ip))

            contexto = ssl.create_default_context(
                cadata=maquina.certificado_agente
            )

            conexion = HTTPSConnection(
                host=ip,
                port=8765,
                context=contexto,
                timeout=10
            )

            try:

                conexion.request(
                    "GET",
                    "/diagnostico",
                    headers={
                        "Authorization": f"Bearer {token}"
                    }
                )

                respuesta = conexion.getresponse()

                if respuesta.status == 401:
                    return "El agente rechazó el token de autenticación."

                if respuesta.status != 200:
                    return f"El agente respondió con error HTTP {respuesta.status}."

                contenido = respuesta.read(65537)

                if len(contenido) > 65536:
                    return "La respuesta del agente es demasiado extensa."

                datos = json.loads(contenido)

                if not isinstance(datos, dict):
                    return "El agente devolvió un diagnóstico inválido."

                return (
                    f"Diagnóstico remoto - {maquina.nombre}\n"
                    f"IP: {maquina.ip}\n\n"
                    + json.dumps(datos, indent=4, ensure_ascii=False)
                )

            finally:

                conexion.close()

        except ssl.SSLError:

            return "No se pudo verificar el certificado HTTPS del agente."

        except TimeoutError:

            return "El agente no respondió dentro del tiempo esperado."

        except (InvalidToken, KeyError):

            return "No se pudo recuperar el token del agente."

        except ValueError:

            return "La configuración o respuesta del agente no es válida."

        except (OSError, HTTPException):

            return "No se pudo establecer comunicación con el agente."