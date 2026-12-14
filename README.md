# ParkUPS · Fase 3

**Ángel Andrade y Eduardo Chávez** · Sistemas Distribuidos · Universidad Politécnica Salesiana

El servidor central valida los movimientos del parqueadero. Las garitas envían eventos por TCP y latidos por UDP. Los paneles reciben el estado de todas las zonas. PostgreSQL conserva tanto los intentos aceptados y rechazados como las placas presentes, las capacidades y los bloqueos.

## Arranque en Windows

1. Abre Docker Desktop y espera a que indique **Engine running**. El proyecto utiliza contenedores Linux. Necesitas Python 3.10 o superior en Windows para el asistente y los clientes externos. La primera construcción descarga imágenes y el controlador de PostgreSQL.
2. Extrae el ZIP completo o clona el proyecto. Entra en la carpeta que contiene `compose.yaml`.
3. Haz doble clic en **INICIAR.cmd** o ejecuta este único comando en PowerShell.

```powershell
python iniciar.py
```

El asistente crea un archivo local `.env` con una contraseña aleatoria si todavía no existe, valida la configuración, construye las cuatro imágenes y ejecuta Docker Compose. Espera a que los servicios estén disponibles, consulta la zona B y prueba la conexión desde Windows. Conserva el mismo `.env` mientras uses el volumen de PostgreSQL. Nunca lo subas a Git ni lo muestres en el video.

Por defecto quedan **seis contenedores en funcionamiento**. La base, la central, un panel y tres garitas de la zona B. El administrador termina al completar cada orden. El arranque queda confirmado cuando aparecen tres líneas con **OK**. Para repetir solo la verificación usa `python verificar.py`.

El host ejecuta el asistente y los clientes de prueba. El servidor, las garitas y PostgreSQL se ejecutan en Docker Desktop. Puedes dejar VirtualBox y el contenedor de prácticas anteriores apagados.

## Uso diario

Ejecuta cada orden desde la raíz del proyecto. Los comandos del administrador se ejecutan dentro de la red de Docker.

```powershell
docker compose ps
docker compose run --rm admin CONSULTAR B
docker compose run --rm admin HISTORIAL 10
docker compose logs -f --tail 25 panel
```

Presiona Ctrl+C para salir de los registros. Los servicios siguen activos en segundo plano.

Para abrir **clientes externos en Windows**, usa dos terminales de PowerShell en esta misma carpeta. El panel ocupa la primera. El administrador interactivo de la segunda acepta órdenes como `CONSULTAR B`, `BLOQUEAR B`, `DESBLOQUEAR B`, `CAPACIDAD B 200`, `HISTORIAL 10` y `FIN`.

```powershell
python -m panel.panel --host 127.0.0.1 --port-udp 5200 --nombre Windows
```

```powershell
python -m admin.admin --host 127.0.0.1 --port-admin 5101
```

## Servicios

| Servicio | Código | Comunicación | Acceso desde Windows |
| --- | --- | --- | --- |
| central | central/servidor.py | TCP 5100 para eventos, TCP 5101 para administración y UDP 5200 para suscripciones, latidos y estados | Solo 5101/TCP y 5200/UDP en el host local |
| db | db/init.sql y PostgreSQL 16 | TCP 5432, uso exclusivo de la central | Interno |
| garita | garita/garita.py | Envía eventos y latidos a central. El hostname distingue las réplicas | Interno |
| panel | panel/panel.py | Renueva la suscripción UDP y detecta secuencias ausentes | Interno |
| admin | admin/admin.py | Una solicitud TCP por orden, perfil herramientas | Bajo demanda |

El servicio `db` inicializa el esquema SQL al crear el volumen `datos`. La central espera la verificación de PostgreSQL. El resto de los servicios espera la comprobación de los dos puertos TCP de la central y del acceso a la base. Los servicios permanentes tienen la política de reinicio `unless-stopped`.

Cada imagen Python incluye el módulo compartido `comun/protocolo.py` y ejecuta el proceso con un usuario sin privilegios. Solo la imagen central instala el controlador de PostgreSQL. La red de Compose resuelve `central` y `db` por nombre. El puerto TCP 5100 permanece dentro de la red. Por eso la garita de la fase 2 no se conecta directamente desde Windows en este despliegue.

## Configuración y reinicios

- `GARITAS=3`, `ZONA=B` y `TASA=12` controlan las réplicas y los eventos por minuto de cada una.
- `LATIDO=2`, `INACTIVIDAD=6` y `RENOVAR=5` son intervalos en segundos. Cada réplica usa el nombre de su contenedor como parte de su identidad.
- `PERDIDA=0.2` simula una probabilidad del 20 % de omitir cada envío de ESTADO. El valor inicial es cero.
- `CAP_A`, `CAP_B` y `CAP_C` se aplican solo al crear las zonas. Para modificar una zona existente usa el administrador.
- Si cambias `PORT_ADMIN` o `PORT_UDP` en `.env`, adapta también los comandos de los clientes externos. Los valores predeterminados permiten probar el acceso desde Windows sin exponer la base de datos a la red local.

Después de cambiar variables, aplica la configuración con `docker compose up -d --wait`. Tras modificar código, usa `python iniciar.py` para reconstruir también la imagen del administrador.

Para detener el proyecto conservando la base de datos, ejecuta **docker compose down**. Para volver a iniciarlo, ejecuta **docker compose up -d --wait** desde la misma carpeta. La opción `-v` elimina el volumen y el historial. Evítala en la práctica.

## Pruebas y diagnóstico

Sigue [PRUEBAS.md](PRUEBAS.md) para escalar las garitas, probar la recuperación, registrar la pérdida UDP y comparar las imágenes. La guía indica qué evidencias capturar.

- Si falla la conexión al motor, verifica `docker ps` en la misma ventana de PowerShell y espera a que Docker Desktop termine de arrancar.
- Si falla la descarga de una imagen o del controlador, revisa la conexión a Internet y repite el inicio.
- Si un servicio figura como `unhealthy`, ejecuta `docker compose logs --tail 50 db central`. Si reutilizas un volumen, debe conservarse la contraseña de su primer arranque.
- Si un puerto del host está ocupado, cambia su valor en `.env` y vuelve a iniciar. Para ver únicamente los servicios configurados sin imprimir credenciales usa `docker compose --profile herramientas config --services`.

## Comparativa de la central (D6)

Con `python comparar.py` se construyen las dos variantes. El script guarda cada nueva ejecución en comparacion.csv. Los [datos de la prueba del 14 de diciembre de 2026](D6_comparacion.csv) se conservan por separado.

| Base | Tamaño de la imagen (MiB) | Construcción (s) |
| --- | ---: | ---: |
| python:3.12 | 1563,15 | 101,68 |
| python:3.12-slim | 186,61 | 11,75 |

La variante slim ocupa un 88,06 % menos en esta prueba y permite ejecutar la central con el controlador de PostgreSQL. La primera construcción incluyó descargas. Los tiempos pueden variar según la conexión y las capas base disponibles.

## Material de la práctica

La guía de referencia es el Entregable 3 de ParkUPS, actividades D1 a D6. La implementación adapta los sockets y mensajes del Entregable 2. Se empleó ChatGPT con Codex como apoyo en la adaptación del código, la configuración de Compose y la preparación de las pruebas.
