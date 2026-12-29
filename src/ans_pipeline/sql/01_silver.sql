DROP TABLE IF EXISTS silver.operadora, silver.idss CASCADE;

-- Uma linha por operadora, juntando ativas e canceladas.
CREATE TABLE silver.operadora AS
SELECT DISTINCT ON (registro_operadora)
    lpad(dados->>'REGISTRO_OPERADORA', 6, '0')                         AS registro_operadora,
    nullif(regexp_replace(dados->>'CNPJ', '\D', '', 'g'), '')          AS cnpj,
    nullif(dados->>'RAZAO_SOCIAL', '')                                 AS razao_social,
    nullif(dados->>'NOME_FANTASIA', '')                                AS nome_fantasia,
    nullif(dados->>'MODALIDADE', '')                                   AS modalidade,
    nullif(dados->>'CIDADE', '')                                       AS cidade,
    nullif(upper(dados->>'UF'), '')                                    AS uf,
    CASE fonte WHEN 'cadop_ativas' THEN 'ativa' ELSE 'cancelada' END   AS situacao
FROM bronze.linha
WHERE fonte IN ('cadop_ativas', 'cadop_canceladas')
  AND dados->>'REGISTRO_OPERADORA' <> ''
-- Se o registro estiver nos dois arquivos, vale o cadastro ativo.
ORDER BY registro_operadora, situacao;

ALTER TABLE silver.operadora ADD PRIMARY KEY (registro_operadora);

-- Formato largo (IDSS_2016__2015, IDQS_2016__2015...) para longo:
-- uma linha por operadora, ano e indicador.
CREATE TABLE silver.idss AS
WITH longo AS (
    SELECT
        lpad(b.dados->>'REGISTRO_OPERADORA', 6, '0')            AS registro_operadora,
        nullif(regexp_replace(b.dados->>'CNPJ', '\D', '', 'g'), '') AS cnpj,
        nullif(b.dados->>'RAZAO_SOCIAL', '')                    AS razao_social,
        nullif(b.dados->>'MODALIDADE', '')                      AS modalidade,
        regexp_match(c.key, '^(ID[A-Z]{2})_(\d{4})_+(\d{4})$')  AS partes,
        c.value                                                 AS valor_original
    FROM bronze.linha b
    CROSS JOIN LATERAL jsonb_each_text(b.dados) c
    WHERE b.fonte = 'idss'
)
SELECT
    registro_operadora, cnpj, razao_social, modalidade,
    partes[1]      AS indicador,
    partes[2]::int AS ano_avaliacao,
    partes[3]::int AS ano_base,
    CASE WHEN valor_original ~ '^\d+([.,]\d+)?$'
         THEN replace(valor_original, ',', '.')::numeric END AS valor,
    -- De 2009 a 2011 a ANS publica faixas ("0,40 a 0,59"), não notas.
    CASE WHEN valor_original ~ '^\d+([.,]\d+)?\s+a\s+\d+([.,]\d+)?$'
         THEN valor_original END                             AS faixa,
    valor_original
FROM longo
WHERE partes IS NOT NULL
  AND upper(valor_original) NOT IN ('ND', '');

ALTER TABLE silver.idss ADD PRIMARY KEY (registro_operadora, ano_avaliacao, indicador);
