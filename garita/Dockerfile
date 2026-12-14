FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
WORKDIR /app
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin parkups
COPY comun/ /app/comun/
COPY garita/*.py /app/garita/
USER parkups
ENTRYPOINT ["python", "-m", "garita.garita"]
