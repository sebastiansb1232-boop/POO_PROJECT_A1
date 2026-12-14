"""Servidor para probar GaitGuard desde el celular.

    py scripts/serve.py                      # http://localhost:8000  (modo simulado en el PC)
    py scripts/serve.py --host 0.0.0.0       # visible en tu Wi-Fi (sin HTTPS: solo modo simulado)

Los sensores reales del navegador exigen HTTPS. Opciones para obtenerlo:
  1) Tunel (lo más fácil):  cloudflared tunnel --url http://localhost:8000
  2) Certificado local:     mkcert  y luego  --ssl-cert cert.pem --ssl-key key.pem
"""
from __future__ import annotations

import argparse
import socket


def lan_ip() -> str:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="gaitguard_sessions.db", help="archivo SQLite del historial ('memory' = sin guardar)")
    parser.add_argument("--ssl-cert")
    parser.add_argument("--ssl-key")
    args = parser.parse_args()

    try:
        import uvicorn

        from gaitguard.storage import REPOSITORIES
        from gaitguard.web import create_app
    except ImportError:
        raise SystemExit("Faltan dependencias web. Ejecuta:  py -m pip install -e .[web]")

    scheme = "https" if args.ssl_cert else "http"
    host = lan_ip() if args.host == "0.0.0.0" else args.host
    print(f"\nAbre en el celular o el PC:  {scheme}://{host}:{args.port}\n")
    repository = REPOSITORIES.create("memory") if args.db == "memory" else REPOSITORIES.create("sqlite", path=args.db)
    uvicorn.run(create_app(repository=repository), host=args.host, port=args.port, ssl_certfile=args.ssl_cert, ssl_keyfile=args.ssl_key)


if __name__ == "__main__":
    main()
