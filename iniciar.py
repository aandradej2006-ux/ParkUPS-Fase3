"""Arranque desde Windows o Linux. Solo requiere Python y Docker Compose."""
from pathlib import Path
import re
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def preparar(carpeta):
    destino = carpeta / ".env"
    if not destino.exists():
        plantilla = (carpeta / ".env.example").read_text(encoding="utf-8")
        contenido = re.sub(r"(?m)^POSTGRES_PASSWORD=$",
                           "POSTGRES_PASSWORD=" + secrets.token_hex(24), plantilla)
        with destino.open("x", encoding="utf-8", newline="\n") as salida:
            salida.write(contenido)
        print("Se creó .env con una clave local. Consérvalo y no lo subas a Git.", flush=True)
    if not re.search(r"(?m)^POSTGRES_PASSWORD=.+$", destino.read_text(encoding="utf-8-sig")):
        raise SystemExit("Completa POSTGRES_PASSWORD en tu .env y vuelve a ejecutar el inicio.")


def ejecutar(*orden):
    print("\n>", " ".join(orden), flush=True)
    subprocess.run(orden, cwd=ROOT, check=True)


def main():
    try:
        preparar(ROOT)
        ejecutar("docker", "compose", "--profile", "herramientas", "config", "--quiet")
        prueba = subprocess.run(["docker", "info", "--format", "{{.OSType}}"],
                                text=True, capture_output=True, timeout=30, cwd=ROOT)
        if prueba.returncode:
            print(prueba.stderr.strip(), file=sys.stderr)
            raise SystemExit("No hay acceso al motor. Abre Docker Desktop, espera a que indique "
                             "Engine running y ejecuta docker ps en tu PowerShell.")
        if prueba.stdout.strip() != "linux":
            raise SystemExit("Este proyecto necesita el motor de contenedores Linux.")
        ejecutar("docker", "compose", "--profile", "herramientas", "build")
        ejecutar("docker", "compose", "up", "-d", "--wait", "--wait-timeout", "150")
        ejecutar("docker", "compose", "ps")
        ejecutar("docker", "compose", "run", "--rm", "-T", "admin", "CONSULTAR", "B")
        ejecutar(sys.executable, "verificar.py")
    except FileNotFoundError as exc:
        raise SystemExit(f"No se encontró {exc.filename}. Revisa la instalación y la carpeta extraída.")
    except subprocess.TimeoutExpired:
        raise SystemExit("Docker no respondió a tiempo. Comprueba docker ps.")
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"Falló el paso anterior (código {exc.returncode}). Revisa la salida y, si ya "
                         "se crearon los servicios, ejecuta docker compose logs --tail 40 db central.")


if __name__ == "__main__":
    main()
