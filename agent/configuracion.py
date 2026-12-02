import os
import secrets
import ipaddress
from pathlib import Path

from dotenv import dotenv_values
from generar_certificado import generar_certificado

CARPETA = Path(os.environ["LOCALAPPDATA"]) / "LozAI-Agent"

PUERTO = 8765

def obtener_token():

    CARPETA.mkdir(parents=True, exist_ok=True)

    archivo = CARPETA / ".env"

    if not archivo.exists():

        token = secrets.token_hex(32)

        archivo.write_text(
            f"LOZAI_AGENT_TOKEN={token}\n",
            encoding="utf-8"
        )

    configuracion = dotenv_values(archivo)

    token = configuracion.get("LOZAI_AGENT_TOKEN") or ""

    if len(token) < 32:
        raise RuntimeError("El token no es válido.")

    return token

def obtener_certificado(ip):

    ip = str(ipaddress.IPv4Address(ip))

    carpeta = CARPETA / "certs" / ip

    certificado = carpeta / "cert.pem"
    clave = carpeta / "key.pem"

    if not certificado.exists() and not clave.exists():

        generar_certificado(ip, carpeta)

    if not certificado.exists() or not clave.exists():

        raise RuntimeError(
            "La configuración del certificado está incompleta."
        )

    return certificado, clave

def preparar_configuracion(ip):

    token = obtener_token()

    certificado, clave = obtener_certificado(ip)

    return {
        "ip": ip,
        "puerto": PUERTO,
        "token": token,
        "certificado": certificado,
        "clave": clave
    }