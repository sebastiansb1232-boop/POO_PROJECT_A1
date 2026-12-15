"""Servidor para probar GaitGuard en la PC y en el celular.

    py scripts/serve.py              # solo esta PC: http://localhost:8000
    py scripts/serve.py --https      # PC y celular en la misma red, con sensores (recomendado)

Los sensores del celular exigen HTTPS. Hay dos caminos:
  1) --https: la PC crea su propio certificado y el celular entra a https://<ip-de-la-pc>:8000.
     No depende de ningún DNS. El navegador muestra una advertencia la primera vez: se acepta.
  2) Túnel:  cloudflared tunnel --url http://localhost:8000  (depende del DNS de la red).
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor web de GaitGuard")
    parser.add_argument("--https", action="store_true", help="HTTPS con certificado propio, visible en la red local")
    parser.add_argument("--host", default=None, help="por defecto 127.0.0.1 (o 0.0.0.0 con --https)")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="gaitguard_sessions.db", help="archivo SQLite del historial ('memory' = sin guardar)")
    parser.add_argument("--ssl-cert", help="certificado propio (en lugar de --https)")
    parser.add_argument("--ssl-key")
    args = parser.parse_args()

    try:
        import uvicorn

        from gaitguard.storage import REPOSITORIES
        from gaitguard.web import create_app
        from gaitguard.web.tls import SelfSignedCertificate, local_ips
    except ImportError:
        raise SystemExit("Faltan dependencias web. Ejecuta:  py -m pip install -e .[web]")

    cert, key = args.ssl_cert, args.ssl_key
    ips = local_ips()
    if args.https:
        tls = SelfSignedCertificate(ROOT / ".certs", tuple(ips)).ensure()
        cert, key = str(tls.cert_path), str(tls.key_path)
    host = args.host or ("0.0.0.0" if cert else "127.0.0.1")
    scheme = "https" if cert else "http"

    print()
    print(f"  En esta PC:   {scheme}://localhost:{args.port}")
    if host == "0.0.0.0":
        for ip in ips[:-1]:
            print(f"  En el celular: {scheme}://{ip}:{args.port}   (misma red Wi-Fi o hotspot)")
        if args.https:
            print("\n  La primera vez el navegador avisa que el certificado no es de confianza:")
            print("  Chrome: 'Configuración avanzada' > 'Acceder a ... (sitio no seguro)'.  Safari: 'Mostrar detalles' > 'visitar este sitio web'.")
            print("  Si el celular no carga: permite Python en el Firewall de Windows (redes privadas Y públicas).")
    else:
        print("  Para el celular con sensores:  py scripts/serve.py --https")
    print()

    repository = REPOSITORIES.create("memory") if args.db == "memory" else REPOSITORIES.create("sqlite", path=args.db)
    uvicorn.run(create_app(repository=repository), host=host, port=args.port, ssl_certfile=cert, ssl_keyfile=key)


if __name__ == "__main__":
    main()
