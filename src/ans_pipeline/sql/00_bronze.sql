CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- JSONB: uma coluna nova na origem não quebra a carga.
CREATE TABLE IF NOT EXISTS bronze.linha (
    fonte        text        NOT NULL,
    arquivo      text        NOT NULL,
    dados        jsonb       NOT NULL,
    carregado_em timestamptz NOT NULL DEFAULT now()
);
