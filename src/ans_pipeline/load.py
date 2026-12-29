"""Carga: grava cada linha dos CSVs como JSONB na camada bronze."""
import csv
import io
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import psycopg

from .config import COLUNAS_DESCARTADAS, FONTES

log = logging.getLogger(__name__)


def ler_csv(caminho: Path) -> Iterator[dict[str, str]]:
    conteudo = caminho.read_bytes()
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = conteudo.decode("latin-1")
    leitor = csv.DictReader(io.StringIO(texto, newline=""), delimiter=";")
    if "REGISTRO_OPERADORA" not in [c.strip().upper() for c in leitor.fieldnames or []]:
        raise ValueError(f"{caminho.name}: coluna REGISTRO_OPERADORA ausente, o formato mudou?")
    for linha in leitor:
        # Caixa alta porque a ANS já alternou "Razao_Social" e "RAZAO_SOCIAL".
        limpa = {k.strip().upper(): (v or "").strip() for k, v in linha.items() if k}
        yield {k: v for k, v in limpa.items() if k not in COLUNAS_DESCARTADAS}


def carregar_bronze(conn: psycopg.Connection, origem: Path) -> int:
    total = 0
    with conn.cursor() as cur:
        cur.execute("TRUNCATE bronze.linha")
        with cur.copy("COPY bronze.linha (fonte, arquivo, dados) FROM STDIN") as copy:
            for fonte in FONTES:
                n = 0
                for linha in ler_csv(origem / fonte.arquivo):
                    dados = json.dumps(linha, ensure_ascii=False)
                    copy.write_row((fonte.nome, fonte.arquivo, dados))
                    n += 1
                log.info("bronze: %s, %d linhas", fonte.arquivo, n)
                total += n
    return total
