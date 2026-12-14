"""Persistencia. Una transacción corta por operación, con el commit antes del ACK."""
import json
from contextlib import contextmanager
from os import getenv, environ

CAMPOS = ("id", "garita", "zona", "mov", "placa", "vehiculo", "ts")


class NoDisponible(Exception):
    """La central no puede garantizar que se guardó el resultado."""


@contextmanager
def postgres():
    import psycopg
    from psycopg.rows import dict_row

    try:
        with psycopg.connect(
            host=getenv("DB_HOST", "db"), port=int(getenv("DB_PORT", "5432")),
            dbname=getenv("POSTGRES_DB", "parkups"), user=getenv("POSTGRES_USER", "parkups"),
            password=environ["POSTGRES_PASSWORD"], connect_timeout=3,
            options="-c statement_timeout=4000", row_factory=dict_row
        ) as conexion:
            yield conexion
    except psycopg.Error as exc:
        # No registrar cadenas de conexión ni secretos.
        raise NoDisponible(type(exc).__name__) from exc


def resumen(cx):
    filas = cx.execute("""
        SELECT z.zona, z.capacidad, z.bloqueada, COUNT(o.placa) AS ocupados
        FROM zonas z LEFT JOIN ocupacion o ON o.zona=z.zona
        GROUP BY z.zona, z.capacidad, z.bloqueada ORDER BY z.zona
    """)
    return {r["zona"]: {"capacidad": r["capacidad"], "ocupados": r["ocupados"],
                        "libres": r["capacidad"] - r["ocupados"],
                        "bloqueada": bool(r["bloqueada"])} for r in filas}


class Almacen:
    def __init__(self, conectar=postgres):
        self.conectar = conectar

    def iniciar(self, capacidades):
        with self.conectar() as cx:
            for zona, capacidad in zip("ABC", capacidades):
                cx.execute("""INSERT INTO zonas (zona, capacidad) VALUES (%s,%s)
                              ON CONFLICT (zona) DO NOTHING""", (zona, capacidad))
            return resumen(cx)

    def total(self):
        with self.conectar() as cx:
            return cx.execute("SELECT COUNT(*) AS n FROM eventos").fetchone()["n"]

    def historial(self, n):
        with self.conectar() as cx:
            filas = cx.execute("""
                SELECT id,garita,zona,mov,placa,vehiculo,ts,resultado,motivo
                FROM eventos ORDER BY orden DESC LIMIT %s""", (n,))
            return list(reversed([dict(f) for f in filas]))

    def configurar(self, zona, op, n):
        with self.conectar() as cx:
            if op == "CAPACIDAD":
                if type(n) is not int or not 1 <= n <= 10**9 or n < resumen(cx)[zona]["ocupados"]:
                    return None
                cx.execute("UPDATE zonas SET capacidad=%s WHERE zona=%s", (n, zona))
            else:
                cx.execute("UPDATE zonas SET bloqueada=%s WHERE zona=%s", (op == "BLOQUEAR", zona))
            return resumen(cx)

    def registrar(self, m, sesion, seq):
        # La exclusión mutua de la única central serializa los cambios al último cupo.
        zona, placa, mov = m["zona"], m["placa"], m["mov"]
        with self.conectar() as cx:
            anterior = cx.execute("""
                SELECT id,garita,zona,mov,placa,vehiculo,ts,respuesta
                FROM eventos WHERE garita=%s AND id=%s""", (m["garita"], m["id"])).fetchone()
            if anterior:
                if any(anterior[k] != m[k] for k in CAMPOS):
                    return {"tipo": "ERROR", "motivo": "ID_REUTILIZADO"}, None
                # Un ACK perdido se recupera aun después de reiniciar el proceso.
                return json.loads(anterior["respuesta"]), resumen(cx)

            actual = resumen(cx)[zona]
            existe = cx.execute("SELECT zona FROM ocupacion WHERE placa=%s", (placa,)).fetchone()
            motivo = None
            if mov == "ENTRADA":
                if actual["bloqueada"]:
                    motivo = "ZONA_BLOQUEADA"
                elif actual["libres"] <= 0:
                    motivo = "ZONA_LLENA"
                elif existe:
                    motivo = "PLACA_YA_PRESENTE"
                else:
                    cx.execute("INSERT INTO ocupacion (placa,zona,vehiculo) VALUES (%s,%s,%s)",
                               (placa, zona, m["vehiculo"]))
            elif not existe or existe["zona"] != zona:
                motivo = "SIN_ENTRADA_PREVIA"
            else:
                cx.execute("DELETE FROM ocupacion WHERE placa=%s AND zona=%s", (placa, zona))

            zonas = resumen(cx)
            r = {"tipo": "NACK" if motivo else "ACK", "id": m["id"], "zona": zona,
                 "motivo": motivo, "sesion": sesion, "seq": seq + int(motivo is None),
                 **zonas[zona]}
            cx.execute("""
                INSERT INTO eventos
                (id,garita,zona,mov,placa,vehiculo,ts,resultado,motivo,respuesta)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                tuple(m[k] for k in CAMPOS) + (r["tipo"], motivo, json.dumps(r)))
            return r, zonas
