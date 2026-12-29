"""Orquestra bronze, silver, gold e testes em uma única transação."""
import logging
from importlib.resources import files
from pathlib import Path

import psycopg

from .load import carregar_bronze
from .quality import validar

log = logging.getLogger(__name__)


def executar_sql(conn: psycopg.Connection, nome: str) -> None:
    log.info("executando %s", nome)
    conn.execute((files("ans_pipeline") / "sql" / nome).read_text(encoding="utf-8"))


def processar(database_url: str, origem: Path, minimo_notas: int = 10_000) -> None:
    # Se algo falhar, inclusive a qualidade, há rollback e a versão anterior continua valendo.
    with psycopg.connect(database_url) as conn:
        executar_sql(conn, "00_bronze.sql")
        carregar_bronze(conn, origem)
        executar_sql(conn, "01_silver.sql")
        executar_sql(conn, "02_gold.sql")
        validar(conn, minimo_notas)
