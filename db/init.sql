-- Se ejecuta automáticamente cuando PostgreSQL inicializa el volumen.
BEGIN;

CREATE TABLE IF NOT EXISTS zonas (
    zona VARCHAR(1) PRIMARY KEY CHECK (zona IN ('A','B','C')),
    capacidad INTEGER NOT NULL CHECK (capacidad > 0),
    bloqueada BOOLEAN NOT NULL DEFAULT FALSE
);

-- Una misma placa solo puede estar en una zona.
CREATE TABLE IF NOT EXISTS ocupacion (
    placa VARCHAR(8) PRIMARY KEY,
    zona VARCHAR(1) NOT NULL REFERENCES zonas(zona),
    vehiculo VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS eventos (
    orden BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    garita VARCHAR(64) NOT NULL,
    id VARCHAR(64) NOT NULL,
    zona VARCHAR(1) NOT NULL REFERENCES zonas(zona),
    mov VARCHAR(7) NOT NULL CHECK (mov IN ('ENTRADA','SALIDA')),
    placa VARCHAR(8) NOT NULL,
    vehiculo VARCHAR(64) NOT NULL,
    ts VARCHAR(64) NOT NULL,
    registrado TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resultado VARCHAR(4) NOT NULL CHECK (resultado IN ('ACK','NACK')),
    motivo VARCHAR(64),
    respuesta TEXT NOT NULL,
    UNIQUE (garita, id)
);
COMMIT;
