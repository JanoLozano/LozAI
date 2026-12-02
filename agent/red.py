import socket
import ipaddress
import psutil

def obtener_ips():
    ips = []

    interfaces = psutil.net_if_addrs()
    estados = psutil.net_if_stats()

    for nombre, direcciones in interfaces.items():

        if nombre not in estados or not estados[nombre].isup:
            continue

        for direccion in direcciones:

            if direccion.family != socket.AF_INET:
                continue

            ip = ipaddress.ip_address(direccion.address)

            if ip.is_loopback or ip.is_link_local or ip.is_unspecified:
                continue

            if str(ip) not in ips:
                ips.append(str(ip))

    return ips

def obtener_ip():
    ips = obtener_ips()

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as conexion:
            conexion.connect(("8.8.8.8", 80))

            ip = conexion.getsockname()[0]

            if ip in ips:
                return ip

    except OSError:
        pass

    return ips[0] if ips else None