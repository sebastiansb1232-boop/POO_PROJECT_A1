"""Certificado HTTPS autofirmado para probar con el celular en la misma red.

Los navegadores solo entregan el acelerómetro en páginas seguras (HTTPS). Un túnel
como cloudflared lo resuelve, pero depende del DNS de la red. Esta clase evita ese
problema: crea un certificado propio para las IP de la PC, y el celular entra
directo a ``https://<ip-de-la-pc>:8000`` aceptando una advertencia una sola vez.
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import socket
from dataclasses import dataclass
from pathlib import Path

from gaitguard.exceptions import ConfigError

_VALID_DAYS = 365


def local_ips() -> list[str]:
    """IP de la PC en la red actual (la que usaría para salir a internet) + localhost."""
    ips = ["127.0.0.1"]
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        ip = probe.getsockname()[0]
        if ip not in ips:
            ips.insert(0, ip)
    except OSError:
        pass
    finally:
        probe.close()
    return ips


@dataclass(frozen=True)
class SelfSignedCertificate:
    """Par certificado + llave en ``folder``. Se regenera si faltan IP nuevas."""

    folder: Path
    ips: tuple[str, ...]

    @property
    def cert_path(self) -> Path:
        return self.folder / "cert.pem"

    @property
    def key_path(self) -> Path:
        return self.folder / "key.pem"

    def ensure(self) -> "SelfSignedCertificate":
        """Crea el certificado si no existe o si no cubre las IP actuales."""
        if not (self.cert_path.exists() and self.key_path.exists() and self._covers_ips()):
            self._generate()
        return self

    # --- detalles ---------------------------------------------------------
    def _x509(self):
        try:
            from cryptography import x509
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import ec
            from cryptography.x509.oid import NameOID
        except ImportError:
            raise ConfigError("Falta la librería 'cryptography'. Ejecuta:  py -m pip install -e .[web]") from None
        return x509, hashes, serialization, ec, NameOID

    def _covers_ips(self) -> bool:
        x509, *_ = self._x509()
        try:
            cert = x509.load_pem_x509_certificate(self.cert_path.read_bytes())
            names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            covered = {str(ip) for ip in names.get_values_for_type(x509.IPAddress)}
            still_valid = cert.not_valid_after_utc > dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)
        except (ValueError, x509.ExtensionNotFound, OSError):
            return False
        return still_valid and set(self.ips) <= covered

    def _generate(self) -> None:
        x509, hashes, serialization, ec, NameOID = self._x509()
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "GaitGuard local")])
        now = dt.datetime.now(dt.timezone.utc)
        alt_names = [x509.DNSName("localhost"), *(x509.IPAddress(ipaddress.ip_address(ip)) for ip in self.ips)]
        cert = (
            x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5))
            .not_valid_after(now + dt.timedelta(days=_VALID_DAYS))
            .add_extension(x509.SubjectAlternativeName(alt_names), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(key, hashes.SHA256())
        )
        self.folder.mkdir(parents=True, exist_ok=True)
        self.key_path.write_bytes(key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        self.cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
