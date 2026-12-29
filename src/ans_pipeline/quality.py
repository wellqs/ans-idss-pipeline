"""Testes de qualidade: cada consulta devolve as linhas com problema."""
import logging

import psycopg

log = logging.getLogger(__name__)

ERROS = {
    "nota fora do intervalo de 0 a 1":
        "SELECT * FROM gold.fato_idss WHERE nota_geral NOT BETWEEN 0 AND 1",
    "valor em formato desconhecido":
        """SELECT DISTINCT valor_original, indicador, ano_avaliacao FROM silver.idss
           WHERE valor IS NULL AND faixa IS NULL""",
    "ano sem nenhuma nota":
        """SELECT ano FROM generate_series(2012, (SELECT max(ano_avaliacao) FROM silver.idss)) ano
           WHERE NOT EXISTS (SELECT 1 FROM gold.fato_idss WHERE ano_avaliacao = ano)""",
}
AVISOS = {
    "operadora avaliada sem cadastro no CADOP":
        "SELECT registro_operadora FROM gold.dim_operadora WHERE situacao = 'sem cadastro'",
    "operadora sem modalidade":
        "SELECT registro_operadora FROM gold.dim_operadora WHERE modalidade = 'Não Informada'",
}


class QualidadeError(RuntimeError):
    pass


def validar(conn: psycopg.Connection, minimo_notas: int) -> None:
    falhas = []
    total = conn.execute("SELECT count(*) FROM gold.fato_idss").fetchone()[0]
    if total < minimo_notas:
        falhas.append(f"só {total} notas carregadas, o mínimo é {minimo_notas}")
    for nome, sql in ERROS.items():
        linhas = conn.execute(sql).fetchall()
        if linhas:
            falhas.append(f"{nome}: {len(linhas)} caso(s), ex.: {linhas[:3]}")
    for nome, sql in AVISOS.items():
        linhas = conn.execute(sql).fetchall()
        if linhas:
            log.warning("%s: %d caso(s)", nome, len(linhas))
    if falhas:
        raise QualidadeError("; ".join(falhas))
    log.info("qualidade: ok, %d notas", total)
