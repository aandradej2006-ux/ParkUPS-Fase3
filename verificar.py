"""Verificación desde el host sin modificar la ocupación ni el historial."""
import argparse
import os
from pathlib import Path
import socket
import time
from comun.protocolo import conexion, pedir, decodificar
from panel.panel import SUSCRIBIR


def entorno():
    ruta = Path(__file__).with_name(".env")
    valores = {}
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            clave, _, valor = linea.partition("=")
            if clave in {"PORT_UDP", "PORT_ADMIN", "GARITAS", "PUBLICAR_EN"}:
                valores[clave] = valor.strip().strip("'\"")
    return {**valores, **os.environ}


def consultar(host, puerto, tipo="CONSULTAR", **extras):
    with conexion(host, puerto) as canal:
        r = pedir(canal, {"tipo": tipo, **extras})
    if r.get("tipo") != "ACK":
        raise ValueError(r.get("motivo", "Respuesta administrativa inválida"))
    return r


def verificar(host, admin, udp, cantidad, espera):
    destino = (socket.gethostbyname(host), udp)
    inicio = time.monotonic()
    ultimas = {}
    vistos = set()
    suscrito = False
    sesion = None
    print(f"Verificando desde el host {host} por TCP {admin} y UDP {udp}...", flush=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as panel:
        panel.settimeout(1.0)
        while time.monotonic() - inicio < espera:
            r = consultar(host, admin)
            if r["sesion"] != sesion:
                vistos.clear()
                suscrito = False
                sesion = r["sesion"]
            panel.sendto(SUSCRIBIR, destino)
            try:
                datos, origen = panel.recvfrom(65535)
            except socket.timeout:
                continue
            if origen != destino:
                continue
            m = decodificar(datos)
            if m.get("tipo") != "ESTADO" or m.get("sesion") != sesion:
                continue
            suscrito = True
            ultimas = m["garitas"]
            activas = {g for g, estado in ultimas.items() if estado == "ACTIVA"}
            if len(activas) == cantidad:
                eventos = consultar(host, admin, "HISTORIAL", n=200)["eventos"]
                vistos.update(e["garita"] for e in eventos)
                if activas and activas.issubset(vistos):
                    print("OK · TCP administrativo y respuesta UDP del panel externo")
                    print("OK · Garitas activas con movimientos en HISTORIAL:", ", ".join(sorted(activas)))
                    print("OK · Eventos en PostgreSQL:", r["eventos"], "| sesión:", sesion)
                    print("Garitas inactivas:", ", ".join(g for g in ultimas if g not in activas) or "ninguna")
                    return
            time.sleep(0.45)
    if not suscrito:
        raise ValueError("No llegó ESTADO de la sesión. Verifica el puerto UDP, el panel y PERDIDA.")
    raise ValueError(f"Se esperaban {cantidad} garitas activas con eventos. Estado recibido: {ultimas}. "
                     "Consulta docker compose logs --tail 20 central garita.")


def main():
    env = entorno()
    p = argparse.ArgumentParser(description="Comprueba el acceso externo y las réplicas")
    host = env.get("PUBLICAR_EN", "127.0.0.1")
    p.add_argument("--host", default="127.0.0.1" if host == "0.0.0.0" else host)
    p.add_argument("--port-admin", type=int, default=env.get("PORT_ADMIN", "5101"))
    p.add_argument("--port-udp", type=int, default=env.get("PORT_UDP", "5200"))
    p.add_argument("--garitas", type=int, default=env.get("GARITAS", "3"))
    p.add_argument("--espera", type=float, default=35)
    cfg = p.parse_args()
    try:
        verificar(cfg.host, cfg.port_admin, cfg.port_udp, cfg.garitas, cfg.espera)
    except (ValueError, OSError, EOFError) as exc:
        raise SystemExit(f"Verificación pendiente. {exc}")


if __name__ == "__main__":
    main()
