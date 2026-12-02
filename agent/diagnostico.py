import socket
import platform
import psutil
from pathlib import Path
from datetime import datetime, timezone

def convertir_gb(valor):
    return round(valor / (1024 ** 3), 2)

def obtener_diagnostico():
    memoria = psutil.virtual_memory()
    disco = psutil.disk_usage(Path.home().anchor)
    bateria = psutil.sensors_battery()

    return {
        "equipo": socket.gethostname(),
        "sistema_operativo": platform.system(),
        "version": platform.release(),
        "arquitectura": platform.machine(),

        "cpu": {
            "uso": psutil.cpu_percent(interval=1),
            "nucleos_fisicos": psutil.cpu_count(logical=False),
            "nucleos_logicos": psutil.cpu_count(logical=True)
        },

        "ram": {
            "total_gb": convertir_gb(memoria.total),
            "disponible_gb": convertir_gb(memoria.available),
            "uso_porcentaje": memoria.percent
        },

        "disco": {
            "total_gb": convertir_gb(disco.total),
            "libre_gb": convertir_gb(disco.free),
            "uso_porcentaje": disco.percent
        },

        "procesos_activos": len(psutil.pids()),

        "bateria": {
            "porcentaje": bateria.percent,
            "conectada": bateria.power_plugged
        } if bateria else None,

        "fecha": datetime.now(timezone.utc).isoformat()
    }