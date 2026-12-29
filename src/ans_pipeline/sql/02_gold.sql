DROP TABLE IF EXISTS gold.dim_operadora, gold.fato_idss CASCADE;

-- Toda operadora avaliada entra, mesmo sem cadastro no CADOP.
CREATE TABLE gold.dim_operadora AS
WITH avaliada AS (
    SELECT DISTINCT ON (registro_operadora)
        registro_operadora, cnpj, razao_social, modalidade
    FROM silver.idss
    ORDER BY registro_operadora, ano_avaliacao DESC
)
SELECT
    a.registro_operadora,
    coalesce(o.cnpj, a.cnpj)                                 AS cnpj,
    coalesce(o.razao_social, a.razao_social)                 AS razao_social,
    coalesce(o.nome_fantasia, o.razao_social, a.razao_social) AS nome_exibicao,
    -- Padroniza a caixa: "Cooperativa odontológica" = "Cooperativa Odontológica".
    replace(replace(initcap(coalesce(o.modalidade, a.modalidade, 'Não informada')),
            ' De ', ' de '), ' Em ', ' em ')                 AS modalidade,
    coalesce(o.uf, 'NI')                                     AS uf,
    coalesce(o.situacao, 'sem cadastro')                     AS situacao
FROM avaliada a
LEFT JOIN silver.operadora o USING (registro_operadora);

ALTER TABLE gold.dim_operadora ADD PRIMARY KEY (registro_operadora);

-- Grão: uma operadora em um ano de avaliação. Só notas numéricas (2012 em diante).
CREATE TABLE gold.fato_idss AS
SELECT registro_operadora, ano_avaliacao, ano_base, valor AS nota_geral
FROM silver.idss
WHERE indicador = 'IDSS' AND valor IS NOT NULL;

ALTER TABLE gold.fato_idss
    ADD PRIMARY KEY (registro_operadora, ano_avaliacao),
    ADD FOREIGN KEY (registro_operadora) REFERENCES gold.dim_operadora;

CREATE VIEW gold.idss_por_ano AS
SELECT ano_avaliacao,
       round(avg(nota_geral), 4) AS media_idss,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY nota_geral))::numeric, 4) AS mediana_idss,
       count(*) AS qtd_operadoras
FROM gold.fato_idss
GROUP BY ano_avaliacao;

CREATE VIEW gold.idss_por_modalidade AS
SELECT f.ano_avaliacao, d.modalidade,
       round(avg(f.nota_geral), 4) AS media_idss, count(*) AS qtd_operadoras
FROM gold.fato_idss f JOIN gold.dim_operadora d USING (registro_operadora)
GROUP BY f.ano_avaliacao, d.modalidade;

CREATE VIEW gold.idss_por_uf AS
SELECT f.ano_avaliacao, d.uf,
       round(avg(f.nota_geral), 4) AS media_idss, count(*) AS qtd_operadoras
FROM gold.fato_idss f JOIN gold.dim_operadora d USING (registro_operadora)
GROUP BY f.ano_avaliacao, d.uf;

-- RANK(): notas iguais recebem a mesma posição.
CREATE VIEW gold.ranking_operadoras AS
SELECT f.ano_avaliacao, d.registro_operadora, d.nome_exibicao, d.modalidade, d.uf, f.nota_geral,
       rank() OVER (PARTITION BY f.ano_avaliacao ORDER BY f.nota_geral DESC) AS posicao,
       lag(f.nota_geral) OVER (PARTITION BY f.registro_operadora ORDER BY f.ano_avaliacao)
           AS nota_avaliacao_anterior
FROM gold.fato_idss f JOIN gold.dim_operadora d USING (registro_operadora);
