
import os
import subprocess
import threading

from pathlib import Path


BLOQUEO_ACCIONES = threading.Lock()

SYSTEM32 = Path(
    os.environ.get("SystemRoot", r"C:\Windows")
) / "System32"


def ejecutar_comando(comando, timeout, mensaje_exito):

    if os.name != "nt":

        return {
            "exito": False,
            "detalle": "Esta operación solo está disponible en Windows."
        }

    if not BLOQUEO_ACCIONES.acquire(blocking=False):

        return {
            "exito": False,
            "detalle": "El agente está ejecutando otra operación."
        }

    try:

        resultado = subprocess.run(
            comando,
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        if resultado.returncode != 0:

            return {
                "exito": False,
                "detalle": (
                    f"La operación terminó con código "
                    f"{resultado.returncode}. "
                    "Verificá los permisos del agente."
                )
            }

        return {
            "exito": True,
            "detalle": mensaje_exito
        }

    except subprocess.TimeoutExpired:

        return {
            "exito": False,
            "detalle": (
                "La operación superó el tiempo máximo de espera. "
                "Verificá el estado del equipo antes de reintentar."
            )
        }

    except PermissionError:

        return {
            "exito": False,
            "detalle": "El agente no tiene permisos suficientes."
        }

    except OSError:

        return {
            "exito": False,
            "detalle": "No se pudo iniciar la operación."
        }

    finally:

        BLOQUEO_ACCIONES.release()


def limpiar_cache_dns():

    comando = [
        str(SYSTEM32 / "ipconfig.exe"),
        "/flushdns"
    ]

    return ejecutar_comando(
        comando=comando,
        timeout=15,
        mensaje_exito="La caché DNS se limpió correctamente."
    )


def reiniciar_spooler():

    powershell = (
        SYSTEM32
        / "WindowsPowerShell"
        / "v1.0"
        / "powershell.exe"
    )

    instruccion = (
        "$ErrorActionPreference = 'Stop'; "
        "$servicio = Get-Service -Name Spooler; "
        "if ($servicio.Status -ne 'Running') { "
        "exit 2 }; "
        "Restart-Service -Name Spooler -ErrorAction Stop; "
        "$servicio = Get-Service -Name Spooler; "
        "$servicio.WaitForStatus("
        "'Running', [TimeSpan]::FromSeconds(10));"
    )

    comando = [
        str(powershell),
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        instruccion
    ]

    return ejecutar_comando(
        comando=comando,
        timeout=35,
        mensaje_exito=(
            "El servicio de impresión se reinició correctamente "
            "y se encuentra en ejecución."
        )
    )
