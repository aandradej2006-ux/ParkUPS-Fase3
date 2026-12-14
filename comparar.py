"""D6. Construye dos imágenes de la central y registra cifras reales de Docker."""
import csv
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent


def main():
    resultados = []
    for base in ["python:3.12", "python:3.12-slim"]:
        etiqueta = "parkups-e3-comparacion:" + base.split(":")[1]
        inicio = time.perf_counter()
        subprocess.run(["docker", "build", "--no-cache", "--build-arg", f"BASE={base}",
                        "-f", "central/Dockerfile", "-t", etiqueta, "."], check=True, cwd=ROOT)
        duracion = time.perf_counter() - inicio
        tam = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Size}}",
                                       etiqueta], cwd=ROOT, text=True)
        resultados.append([base, etiqueta, int(tam), round(int(tam) / 2**20, 2), round(duracion, 2)])
    ruta = ROOT / "comparacion.csv"
    with ruta.open("w", encoding="utf-8-sig", newline="") as salida:
        tabla = csv.writer(salida, delimiter=";")
        tabla.writerow(["base", "etiqueta", "bytes", "tamano_MiB", "segundos"])
        tabla.writerows(resultados)
    print("\nImagen base           Tamaño (MiB)    Tiempo (s)")
    for base, _, _, tam, tiempo in resultados:
        print(f"{base:<20} {tam:>12.2f} {tiempo:>13.2f}")
    print("Tabla guardada en", ruta)


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise SystemExit(f"No se completó la comparación: {exc}")
