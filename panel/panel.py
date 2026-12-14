"""Suscripción UDP. Cada actualización contiene la foto completa de las zonas."""
import os
import socket
import sys
import time
from comun.protocolo import argumentos, codificar, decodificar, positivo

SUSCRIBIR = codificar({"tipo": "SUSCRIBIR"})


class Secuencia:
    def __init__(self):
        self.ultimo = None
        self.faltan = set()
        self.atrasados = 0
        self.duplicados = 0

    def aceptar(self, seq, inicial=False):
        if self.ultimo is not None:
            if seq < self.ultimo:
                self.atrasados += 1
                self.faltan.discard(seq)
                return False
            if seq == self.ultimo:
                if not inicial:
                    self.duplicados += 1
                return False
            self.faltan.update(range(self.ultimo + 1, seq))
        self.ultimo = seq
        return True


def mostrar(nombre, estado, cuenta):
    if sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")
    print(f"ParkUPS | {nombre} | sesión {estado['sesion']} | seq {cuenta.ultimo}")
    print("Zona    Capacidad   Ocupados   Libres   Estado")
    for zona, d in estado["zonas"].items():
        situacion = "BLOQUEADA" if d["bloqueada"] else "ABIERTA"
        print(f"{zona:6} {d['capacidad']:10} {d['ocupados']:10} {d['libres']:8}   {situacion}")
    print("Garitas:", "  ".join(f"{g} {v}" for g, v in sorted(estado["garitas"].items())) or "Sin latidos")
    if estado.get("ultimo_evento"):
        e = estado["ultimo_evento"]
        print("Último movimiento:", e["garita"], e["mov"], e["placa"], "zona", e["zona"])
    print("Faltantes detectados:", len(cuenta.faltan), "| Atrasados:", cuenta.atrasados,
          "| Duplicados:", cuenta.duplicados, flush=True)


def main():
    p = argumentos("Panel UDP de ParkUPS", ("udp",))
    p.add_argument("--nombre", default=os.getenv("NOMBRE_PANEL", "Panel-" + socket.gethostname()))
    p.add_argument("--renovar", type=positivo, default=os.getenv("RENOVAR", "5"))
    cfg = p.parse_args()
    if cfg.renovar > 20:
        p.error("RENOVAR debe ser de 20 segundos o menos.")
    destino = None
    renovar = 0
    ultimo_contacto = time.monotonic()
    sesion = None
    anteriores = set()
    estado = None
    cuenta = Secuencia()
    aviso = False
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(0.5)
        print("Esperando ESTADO de", cfg.host, cfg.port_udp, flush=True)
        while True:
            ahora = time.monotonic()
            if ahora >= renovar:
                # Un contenedor recreado puede recibir una IP diferente.
                try:
                    destino = (socket.gethostbyname(cfg.host), cfg.port_udp)
                    sock.sendto(SUSCRIBIR, destino)
                    renovar = ahora + (cfg.renovar if sesion and not aviso else 1)
                except OSError as exc:
                    print("Reintentando suscripción UDP:", exc, flush=True)
                    renovar = ahora + 1
                    time.sleep(0.5)
                    continue
            if ahora - ultimo_contacto > max(6, 2 * cfg.renovar) and not aviso:
                print("Sin actualización reciente. Renovando suscripción...", flush=True)
                aviso = True
            try:
                datos, origen = sock.recvfrom(65535)
                if origen != destino:
                    continue
                m = decodificar(datos)
            except (OSError, ValueError):
                time.sleep(0.05)
                continue
            if m.get("tipo") != "ESTADO" or m["sesion"] in anteriores:
                continue
            if m["sesion"] != sesion:
                print("Suscripción UDP activa. Sesión", m["sesion"], flush=True)
                anteriores.add(sesion)
                sesion = m["sesion"]
                cuenta = Secuencia()
            ultimo_contacto = time.monotonic()
            previo = aviso
            aviso = False
            if cuenta.aceptar(m["seq"], m.get("inicial", False)):
                estado = m
            elif m.get("inicial") and not previo:
                continue
            mostrar(cfg.nombre, estado, cuenta)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
