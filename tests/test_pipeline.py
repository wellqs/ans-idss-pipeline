"""Testes de integração com PostgreSQL real e dados fictícios no formato da ANS."""
import os
from decimal import Decimal

import psycopg
import pytest

from ans_pipeline.pipeline import processar
from ans_pipeline.quality import QualidadeError

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="defina TEST_DATABASE_URL")

CAB = "REGISTRO_OPERADORA;CNPJ;RAZAO_SOCIAL;MODALIDADE"
CADOP = "REGISTRO_OPERADORA;CNPJ;RAZAO_SOCIAL;NOME_FANTASIA;MODALIDADE;CIDADE;UF;TELEFONE;REPRESENTANTE"
ANOS_NOVOS = range(2016, 2026)


def escrever(pasta, nota_a="0,9000"):
    ids = [("000001", "Alfa", "Medicina de Grupo"), ("000002", "Beta", "Cooperativa odontológica"),
           ("000003", "Gama", "Filantropia"), ("000004", "Delta", "Autogestão")]
    notas = {"000001": nota_a, "000002": "0,9000", "000003": "0,5", "000004": "ND"}

    def idss(nome, colunas, valor):
        linhas = [";".join([CAB, *colunas])]
        for reg, razao, mod in ids:
            linhas.append(";".join([reg, "11.111.111/0001-11", razao, mod,
                                    *[valor(reg) for _ in colunas]]))
        (pasta / nome).write_text("\n".join(linhas), encoding="utf-8-sig")

    idss("pda-020-historico-idss-2009_2011.csv",
         ["IDSS_2009_2008", "IDSS_2010__2009", "IDSS_2011_2010"], lambda r: "0,40 a 0,59")
    idss("pda-020-historico-idss-2012_2015.csv",
         [f"IDSS_{a}_{a - 1}" for a in range(2012, 2016)], notas.get)
    idss("pda-020-historico-idss-2016_2025.csv",
         [f"IDSS_{a}{'__' if a == 2016 else '_'}{a - 1}" for a in ANOS_NOVOS], notas.get)
    (pasta / "Relatorio_cadop.csv").write_text(
        f"{CADOP}\n1;11111111000111;Alfa SA;Alfa;Medicina de Grupo;Porto Velho;RO;999;Fulano\n",
        encoding="utf-8")
    (pasta / "Relatorio_cadop_canceladas.csv").write_text(
        f"{CADOP}\n000002;11111111000111;Beta SA;;Cooperativa Odontológica;Natal;RN;999;Fulano\n",
        encoding="utf-8")


@pytest.fixture
def base(tmp_path):
    with psycopg.connect(URL) as conn:
        conn.execute("DROP SCHEMA IF EXISTS bronze, silver, gold CASCADE")
    escrever(tmp_path)
    processar(URL, tmp_path, minimo_notas=1)
    return tmp_path


def consulta(sql):
    with psycopg.connect(URL) as conn:
        return conn.execute(sql).fetchall()


def test_cancelada_mantem_modalidade_e_uf(base):
    assert consulta("""SELECT modalidade, uf, situacao FROM gold.dim_operadora
                       WHERE registro_operadora = '000002'""") == [
        ("Cooperativa Odontológica", "RN", "cancelada")]


def test_sem_cadastro_usa_modalidade_do_idss(base):
    assert consulta("""SELECT modalidade, uf, situacao FROM gold.dim_operadora
                       WHERE registro_operadora = '000003'""") == [
        ("Filantropia", "NI", "sem cadastro")]


def test_empate_recebe_a_mesma_posicao(base):
    assert consulta("""SELECT registro_operadora, posicao FROM gold.ranking_operadoras
                       WHERE ano_avaliacao = 2025 ORDER BY 1""") == [
        ("000001", 1), ("000002", 1), ("000003", 3)]


def test_faixas_e_nd_ficam_fora_das_medias(base):
    assert consulta("SELECT min(ano_avaliacao), count(*) FROM gold.fato_idss") == [(2012, 14 * 3)]


def test_cnpj_tem_um_formato_so(base):
    assert consulta("SELECT DISTINCT cnpj FROM gold.dim_operadora") == [("11111111000111",)]


def test_dados_de_contato_nao_entram_no_banco(base):
    assert consulta("""SELECT count(*) FROM bronze.linha
                       WHERE dados ?| array['TELEFONE', 'REPRESENTANTE']""") == [(0,)]


def test_rodar_de_novo_nao_duplica(base):
    antes = consulta("SELECT count(*) FROM bronze.linha"), consulta("SELECT count(*) FROM gold.fato_idss")
    processar(URL, base, minimo_notas=1)
    assert antes == (consulta("SELECT count(*) FROM bronze.linha"),
                     consulta("SELECT count(*) FROM gold.fato_idss"))


@pytest.mark.parametrize("nota_ruim", ["7,5", "abc"])
def test_dado_ruim_preserva_versao_anterior(base, nota_ruim):
    escrever(base, nota_a=nota_ruim)
    with pytest.raises(QualidadeError):
        processar(URL, base, minimo_notas=1)
    assert consulta("""SELECT DISTINCT nota_geral FROM gold.fato_idss
                       WHERE registro_operadora = '000001'""") == [(Decimal("0.9000"),)]
