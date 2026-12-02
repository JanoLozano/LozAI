import ipaddress
from pathlib import Path
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

def generar_certificado(ip, carpeta):

    ip = ipaddress.ip_address(ip)

    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)

    if (carpeta / "key.pem").exists() or (carpeta / "cert.pem").exists():
        raise RuntimeError("Ya existe un certificado o una clave.")

    clave = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    identidad = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, str(ip))
    ])

    ahora = datetime.now(timezone.utc)

    certificado = (
        x509.CertificateBuilder()
        .subject_name(identidad)
        .issuer_name(identidad)
        .public_key(clave.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(ahora - timedelta(minutes=5))
        .not_valid_after(ahora + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.IPAddress(ip)
            ]),
            critical=False
        )
        .add_extension(
            x509.BasicConstraints(
                ca=False,
                path_length=None
            ),
            critical=True
        )
        .add_extension(
            x509.ExtendedKeyUsage([
                ExtendedKeyUsageOID.SERVER_AUTH
            ]),
            critical=False
        )
        .sign(clave, hashes.SHA256())
    )

    (carpeta / "key.pem").write_bytes(
        clave.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()
        )
    )

    (carpeta / "cert.pem").write_bytes(
        certificado.public_bytes(
            serialization.Encoding.PEM
        )
    )