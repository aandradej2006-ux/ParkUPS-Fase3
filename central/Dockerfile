ARG BASE=python:3.12-slim
FROM ${BASE}
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
WORKDIR /app
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin parkups
COPY central/requirements.txt /app/requirements.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY comun/ /app/comun/
COPY central/*.py /app/central/
USER parkups
EXPOSE 5100/tcp 5101/tcp 5200/udp
ENTRYPOINT ["python", "-m", "central.servidor"]
