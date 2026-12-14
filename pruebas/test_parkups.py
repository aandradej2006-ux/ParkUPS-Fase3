"""Pruebas de lógica con una base temporal que se borra al terminar."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sqlite3
import unittest

from central.almacen import Almacen
from central.servidor import Central
from garita.garita import evento
from panel.panel import Secuencia
from pruebas.doble_sql import base_temporal


class Pruebas(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ruta = Path(tmp.name) / "prueba.sqlite"
        self.db = Almacen(base_temporal(self.ruta))
        self.cfg = SimpleNamespace(capacidades=[100, 1, 50], perdida=0)
        self.c = Central(self.cfg, self.db)
        salida = redirect_stdout(StringIO())
        salida.__enter__()
        self.addCleanup(salida.__exit__, None, None, None)

    def test_ultimo_cupo_y_rechazos(self):
        a = evento("G-B1", "B", "ENTRADA", "GBA-1234")
        b = evento("G-B2", "B", "ENTRADA", "GBB-2222")
        self.assertEqual(self.c.evento(a)["libres"], 0)
        self.assertEqual(self.c.evento(b)["motivo"], "ZONA_LLENA")
        self.assertEqual(self.c.administrar({"tipo": "CAPACIDAD", "zona": "B", "n": 3})["libres"], 2)
        self.c.administrar({"tipo": "BLOQUEAR", "zona": "B"})
        r = self.c.evento(evento("G-B2", "B", "ENTRADA", "GBB-2222"))
        self.assertEqual(r["motivo"], "ZONA_BLOQUEADA")
        self.assertEqual(self.c.evento(evento("G-B1", "B", "SALIDA", "GBA-1234"))["libres"], 3)
        self.assertEqual([e["resultado"] for e in self.db.historial(4)], ["ACK","NACK","NACK","ACK"])
        self.assertEqual(self.c.administrar({"tipo": "HISTORIAL", "n": 1})["eventos"][0]["mov"], "SALIDA")
        self.assertEqual(self.c.administrar({"tipo": "HISTORIAL", "n": 0})["tipo"], "ERROR")

    def test_reinicio_y_reintento_del_mismo_id(self):
        m = evento("G-A1", "A", "ENTRADA", "GPF-2711")
        recibido = self.c.evento(m)
        self.c.administrar({"tipo": "CAPACIDAD", "zona": "A", "n": 12})
        self.c.administrar({"tipo": "BLOQUEAR", "zona": "A"})
        otra = Central(self.cfg, self.db)
        self.assertEqual(otra.zonas["A"]["libres"], 11)
        self.assertTrue(otra.zonas["A"]["bloqueada"])
        self.assertEqual(otra.evento(m), recibido)
        self.assertEqual(otra.evento({**m, "mov": "SALIDA"})["motivo"], "ID_REUTILIZADO")
        self.assertEqual(otra.db.total(), 1)
        self.assertEqual(otra.evento(evento("G-A1", "A", "SALIDA", "GPF-2711"))["tipo"], "ACK")
        self.assertEqual(otra.zonas["A"]["libres"], 12)

    def test_rollback_si_falla_el_historial(self):
        with self.db.conectar() as cx:
            cx.execute("""CREATE TRIGGER fallo BEFORE INSERT ON eventos
                       BEGIN SELECT RAISE(ABORT, 'prueba de fallo'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.evento(evento("G-B1", "B", "ENTRADA", "GBA-1234"))
        self.assertEqual(Central(self.cfg, self.db).zonas["B"]["ocupados"], 0)
        self.assertEqual(self.c.seq, 0)
        self.assertEqual(self.db.total(), 0)

    def test_placas_y_capacidad(self):
        self.c.evento(evento("G-A1", "A", "ENTRADA", "GBA-1234"))
        r = self.c.evento(evento("G-B2", "B", "ENTRADA", "GBA-1234"))
        self.assertEqual(r["motivo"], "PLACA_YA_PRESENTE")
        self.c.evento(evento("G-A1", "A", "ENTRADA", "GBA-3333"))
        self.assertEqual(self.c.administrar({"tipo": "CAPACIDAD", "zona": "A", "n": 1})["tipo"], "ERROR")
        self.assertEqual(self.c.zonas["A"]["ocupados"], 2)

    def test_secuencia_y_orden(self):
        s = Secuencia()
        self.assertTrue(s.aceptar(10, inicial=True))
        self.assertTrue(s.aceptar(12))
        self.assertEqual(s.faltan, {11})
        self.assertFalse(s.aceptar(11))
        self.assertFalse(s.aceptar(12))
        self.assertEqual((s.ultimo, len(s.faltan), s.atrasados, s.duplicados), (12,0,1,1))
