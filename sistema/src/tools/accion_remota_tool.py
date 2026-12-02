
import ssl
import json
import ipaddress
import re

from http.client import HTTPSConnection, HTTPException
from cryptography.fernet import InvalidToken

from .tool import Tool


class AccionRemotaTool(Tool):

    def obtener_ruta(self):

        if not re.fullmatch(
            r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
            self.nombre
        ):

            raise ValueError(
                "El nombre de la herramienta no es válido."
            )

        return "/acciones/" + self.nombre.replace("_", "-")

    def ejecutar(self, maquina):

        if not maquina.activo:

            return False, "La máquina está deshabilitada."

        if not maquina.token_agente_cifrado or not maquina.certificado_agente:

            return False, "La máquina no tiene un agente configurado."

        try:

            ruta = self.obtener_ruta()

            token = maquina.obtener_token_agente()

            ip = str(ipaddress.ip_address(maquina.ip))

            contexto = ssl.create_default_context(
                cadata=maquina.certificado_agente
            )

            conexion = HTTPSConnection(
                host=ip,
                port=8765,
                context=contexto,
                timeout=45
            )

            try:

                conexion.request(
                    "POST",
                    ruta,
                    headers={
                        "Authorization": f"Bearer {token}"
                    }
                )

                respuesta = conexion.getresponse()

                if respuesta.status == 401:

                    return False, (
                        "El agente rechazó el token de autenticación."
                    )

                if respuesta.status == 404:

                    return False, (
                        "La herramienta no está disponible "
                        "en esta versión del agente."
                    )

                if respuesta.status != 200:

                    return False, (
                        f"El agente respondió con error HTTP "
                        f"{respuesta.status}."
                    )

                contenido = respuesta.read(65537)

                if len(contenido) > 65536:

                    return False, (
                        "La respuesta del agente es demasiado extensa."
                    )

                datos = json.loads(contenido)

                if not isinstance(datos, dict):

                    return False, "La respuesta del agente no es válida."

                exito = datos.get("exito")
                detalle = datos.get("detalle")

                if type(exito) is not bool or not isinstance(detalle, str):

                    return False, (
                        "El resultado de la operación no es válido."
                    )

                return exito, detalle

            finally:

                conexion.close()

        except ssl.SSLError:

            return False, (
                "No se pudo verificar el certificado HTTPS del agente."
            )

        except TimeoutError:

            return False, (
                "El agente no respondió dentro del tiempo esperado. "
                "Verificá el equipo antes de reintentar."
            )

        except (InvalidToken, KeyError):

            return False, "No se pudo recuperar el token del agente."

        except ValueError:

            return False, (
                "La configuración o respuesta del agente no es válida."
            )

        except (OSError, HTTPException):

            return False, (
                "No se pudo completar la comunicación con el agente. "
                "Verificá el estado del equipo antes de reintentar."
            )
