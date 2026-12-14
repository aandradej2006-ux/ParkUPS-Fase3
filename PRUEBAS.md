# ParkUPS · Pruebas de la fase 3

Trabaja desde la carpeta de `compose.yaml`. Los resultados que debes documentar son los que observes en tu instalación. No incluyas el contenido de `.env` ni el resultado completo de `docker compose config` en capturas o videos.

## D5.1 y D5.2 · Inicio, estado y consumo

Con Docker Desktop en funcionamiento y el proyecto recién extraído, ejecuta una vez el asistente. Después comprueba los procesos.

```powershell
python iniciar.py
docker compose ps
docker stats --no-stream
docker compose logs -f --tail 25 panel
```

**Evidencia.** Guarda las líneas de verificación, el estado de la base y la central, las tres garitas, el panel y la tabla de CPU y memoria. Ctrl+C termina la vista de registros.

## D5.3 · Red y nombres de servicio

```powershell
docker network inspect parkups-e3_parqueo
docker compose exec garita python -c "import socket; print('central', socket.gethostbyname('central'))"
docker compose exec central python -c "import socket; print('db', socket.gethostbyname('db'))"
```

**Evidencia.** Identifica la red, los contenedores y las direcciones obtenidas por nombre. La red se llama así al usar el nombre de proyecto predeterminado.

## D4 · Escalado de réplicas

```powershell
docker compose up -d --scale garita=3 --wait
python verificar.py --garitas 3
docker compose logs --tail 30 central
docker compose logs --tail 16 panel
docker compose up -d --scale garita=2 --wait
python verificar.py --garitas 2
docker compose logs --tail 20 panel
docker compose up -d --scale garita=3 --wait
```

**Evidencia.** Documenta los tres identificadores, los latidos y los movimientos. Al reducir a dos, espera al menos seis segundos con la configuración inicial. Comprueba que la garita eliminada aparezca como INACTIVA y las otras dos sigan funcionando. Al recuperar la tercera réplica puede aparecer un identificador nuevo.

## D5.4 · Administrador y panel externos

Deja un panel externo abierto en una terminal de Windows.

```powershell
python -m panel.panel --host 127.0.0.1 --port-udp 5200 --nombre Panel-Windows
```

En otra terminal utiliza primero el administrador de Compose y después el de Windows.

```powershell
docker compose run --rm admin CONSULTAR B
docker compose run --rm admin BLOQUEAR B
python -m admin.admin --host 127.0.0.1 --port-admin 5101 CONSULTAR B
docker compose run --rm admin HISTORIAL 10
python -m admin.admin --host 127.0.0.1 --port-admin 5101 DESBLOQUEAR B
```

**Evidencia.** Captura el cambio a BLOQUEADA y el regreso a ABIERTA en el panel, además de la consulta externa. Durante el bloqueo se permiten salidas. Espera algunos movimientos si quieres mostrar un rechazo.

## D5.5 · Reconexión y suscripción

```powershell
docker compose run --rm admin CONSULTAR
docker compose restart central
python verificar.py
docker compose logs --since 2m central garita panel
```

**Evidencia.** Compara la sesión anterior con la nueva. Busca las reconexiones TCP de las garitas y el mensaje de suscripción UDP del panel. El panel vuelve a resolver el nombre de la central en cada renovación.

## D5.6 · Pérdida UDP

Edita únicamente la línea `PERDIDA=0` de `.env` para que quede `PERDIDA=0.2`. Guarda y ejecuta

```powershell
docker compose up -d --no-deps --wait central
docker compose run --rm admin CONSULTAR
docker compose logs -f --tail 30 central panel
```

**Evidencia.** Espera hasta observar omisiones de ESTADO en la central y secuencias faltantes en el panel. El descarte es aleatorio. Una muestra pequeña puede diferir del 20 %. Sal de los registros con Ctrl+C, restaura `PERDIDA=0` y aplica otra vez `docker compose up -d --no-deps --wait central`.

## D5.7 · Persistencia

Consulta los últimos movimientos y anota una placa con su hora. Compara los primeros registros de PostgreSQL antes y después de recrear los servicios. Los comandos asumen el usuario y nombre de base predeterminados. Si los personalizaste, sustituye los valores de `-U` y `-d`.

```powershell
docker compose run --rm admin HISTORIAL 5
docker compose exec -T db psql -U parkups -d parkups -c "SELECT orden,id,placa,resultado FROM eventos ORDER BY orden LIMIT 3"
docker compose down
docker compose up -d --wait
docker compose exec -T db psql -U parkups -d parkups -c "SELECT orden,id,placa,resultado FROM eventos ORDER BY orden LIMIT 3"
docker compose run --rm admin HISTORIAL 20
```

**Evidencia.** Los primeros tres identificadores deben seguir presentes. Los últimos movimientos pueden cambiar mientras las garitas siguen activas. Conserva el mismo archivo `.env` y volumen durante la prueba.

## D6 · Comparación de imágenes

```powershell
python comparar.py
```

Se construyen dos imágenes de prueba con el mismo código y bases Python 3.12 completa y slim. La primera descarga puede tardar y consumir espacio. La medición usa `--no-cache` y registra el tiempo total de cada construcción, que puede incluir descargas de capas base. Anota si las bases ya estaban descargadas. Ninguna imagen reemplaza el servicio en ejecución.

**Evidencia.** Usa la tabla de `comparacion.csv` con los valores medidos en MiB y segundos. Explica cuál usarías para el servidor y por qué.

## Pruebas de desarrollo opcionales

```powershell
python -m unittest discover -s pruebas -v
```

Estas pruebas usan SQLite temporal como sustituto de la conexión durante la prueba local. Solo ayudan a comprobar la lógica del proyecto. El despliegue de Compose utiliza PostgreSQL y su persistencia se verifica en D5.7. El archivo `medir.py` se conserva para ensayos aislados del protocolo de la fase 2. En la fase 3 el puerto de eventos queda interno y la prueba de pérdidas se realiza con el panel y los registros de la central.
