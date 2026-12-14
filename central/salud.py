"""Prueba las dos conexiones TCP y la consulta que requiere PostgreSQL."""
import os
import socket
from comun.protocolo import conexion, pedir


def main():
    with socket.create_connection(("127.0.0.1", int(os.getenv("PORT_TCP", "5100"))), timeout=2):
        pass
    with conexion("127.0.0.1", int(os.getenv("PORT_ADMIN", "5101"))) as canal:
        r = pedir(canal, {"tipo": "CONSULTAR"})
        if r.get("tipo") != "ACK" or not isinstance(r.get("eventos"), int):
            raise SystemExit("La central o la base de datos no están disponibles")


if __name__ == "__main__":
    main()
