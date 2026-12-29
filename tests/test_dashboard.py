"""Abre cada página do painel sobre o banco de teste."""
from pathlib import Path

import pytest

from ans_pipeline.pipeline import processar
from test_pipeline import URL, escrever

pytestmark = pytest.mark.skipif(not URL, reason="defina TEST_DATABASE_URL")
PASTA = Path(__file__).parents[1] / "dashboard"
PAGINAS = ["visao_geral", "estados", "operadoras", "quem_saiu", "metodo"]


@pytest.fixture
def abrir(tmp_path, monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    escrever(tmp_path)
    processar(URL, tmp_path, minimo_notas=1)
    monkeypatch.syspath_prepend(str(PASTA))
    import dados
    import streamlit as st
    st.cache_data.clear()
    monkeypatch.setattr(dados.carregar, "__defaults__", (URL,))

    def _abrir(arquivo, **estado):
        tela = testing.AppTest.from_file(str(PASTA / arquivo), default_timeout=30)
        for chave, valor in estado.items():
            tela.session_state[chave] = valor
        return tela.run()
    return _abrir


def html(tela):
    return " ".join(e.proto.body for e in tela.get("html"))


@pytest.mark.parametrize("ufs", [[], ["RN"], ["NI"]])
@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_abre_sem_erro(abrir, pagina, ufs):
    assert not abrir(f"paginas/{pagina}.py", ano=2012, ufs=ufs).exception


def test_app_mostra_os_numeros_do_banco(abrir):
    tela = abrir("app.py")
    assert not tela.exception
    assert "0,767" in html(tela)  # média de 0,9, 0,9 e 0,5


def test_filtro_muda_os_indicadores(abrir):
    tela = abrir("app.py")
    tela.multiselect(key="ufs").select("RN").run()
    assert "0,900" in html(tela) and "100%" in html(tela)


def test_filtro_sem_resultado_avisa(abrir):
    tela = abrir("paginas/visao_geral.py", ufs=["RN"], modalidades=["Filantropia"])
    assert "Nenhuma operadora" in tela.info[0].value


def test_ficha_da_operadora_respeita_empate(abrir):
    tela = abrir("paginas/operadoras.py", ano=2025, operadora="000002")
    assert not tela.exception
    assert "<strong>1º</strong>" in html(tela)
