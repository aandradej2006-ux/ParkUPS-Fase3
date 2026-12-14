"""Doble local para pruebas sin Docker. El despliegue usa exclusivamente PostgreSQL."""
from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3


class ConexionPrueba:
    def __init__(self, cx):
        self.cx = cx

    def execute(self, consulta, args=()):
        return self.cx.execute(consulta.replace("%s", "?"), args)


def base_temporal(ruta):
    sql = (Path(__file__).resolve().parents[1] / "db" / "init.sql").read_text(encoding="utf-8")
    sql = sql.replace("BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY", "INTEGER PRIMARY KEY")
    with closing(sqlite3.connect(ruta)) as cx:
        cx.executescript(sql)

    @contextmanager
    def conectar():
        with closing(sqlite3.connect(ruta)) as cx:
            cx.row_factory = sqlite3.Row
            cx.execute("PRAGMA foreign_keys=ON")
            with cx:
                yield ConexionPrueba(cx)
    return conectar


if __name__ == "__main__":
    import os
    from central.almacen import Almacen
    from central.servidor import main
    main(Almacen(base_temporal(os.environ["PARKUPS_DB_PRUEBA"])))
