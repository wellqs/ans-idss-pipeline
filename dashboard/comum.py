"""Peças compartilhadas pelas páginas: estilo, filtros, cartões e gráficos."""
from dataclasses import dataclass
from html import escape

import pandas as pd
import plotly.graph_objects as go
import psycopg
import streamlit as st

import dados

PETROLEO, VERDE, LARANJA = "#0f2f3a", "#00a383", "#f47230"
NEUTRO, GRADE, TINTA, TINTA_2 = "#9db4ba", "#e3eaec", "#12313a", "#56707a"

CSS = """
<style>
.block-container {max-width: 1180px; padding-top: 2.2rem;}
[data-testid="stHeader"] {background: transparent;}
[class*="st-key-cartao"] {background: #fff; border-radius: 14px; padding: 20px 22px;
  border: 1px solid #e3eaec; height: 100%;}
.marca {color: #fff; font-size: 1.35rem; font-weight: 600; margin: 0;}
.submarca {color: #a9c1c7; font-size: .85rem; margin: 0 0 .5rem;}
.manchete {font-size: 1.9rem; font-weight: 600; line-height: 1.25; margin: .4rem 0 .2rem;
  color: #12313a; text-wrap: balance;}
.apoio {color: #56707a; font-size: 1rem; margin: 0;}
.titulo {font-size: 1.05rem; font-weight: 600; margin: 0; color: #12313a;}
.nota {color: #56707a; font-size: .85rem; margin: .1rem 0 0;}
.kpis {display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px;}
.kpi {background: #fff; border: 1px solid #e3eaec; border-radius: 14px; padding: 16px 18px;}
.kpi span {display: block; color: #56707a; font-size: .85rem;}
.kpi strong {display: block; font-size: 1.85rem; font-weight: 600; line-height: 1.3; color: #12313a;}
</style>
"""


@dataclass
class Contexto:
    base: pd.DataFrame      # tudo
    recorte: pd.DataFrame   # filtros de UF e modalidade, todos os anos
    do_ano: pd.DataFrame    # recorte no ano escolhido
    ano: int
    ufs: list[str]
    modalidades: list[str]


@st.cache_data(ttl=600, show_spinner="Lendo o banco...")
def carregar() -> pd.DataFrame:
    return dados.carregar()


def base_ou_aviso() -> pd.DataFrame:
    try:
        base = carregar()
    except psycopg.OperationalError:
        st.error("Não consegui conectar ao banco. Ele está rodando? Use `docker compose up -d db`.")
        st.stop()
    except psycopg.errors.UndefinedTable:
        base = pd.DataFrame()
    if base.empty:
        st.warning("O banco está vazio. Rode antes: `docker compose run --rm pipeline`.")
        st.stop()
    return base


def filtros(base: pd.DataFrame) -> None:
    c1, c2, c3 = st.columns([1, 2, 2])
    c1.selectbox("Ano de avaliação", sorted(base["ano_avaliacao"].unique(), reverse=True), key="ano")
    c2.multiselect("Estado", sorted(base["uf"].unique()), placeholder="Todos", key="ufs")
    c3.multiselect("Modalidade", sorted(base["modalidade"].unique()), placeholder="Todas",
                   key="modalidades")


def contexto() -> Contexto:
    base = base_ou_aviso()
    ano = int(st.session_state.get("ano", base["ano_avaliacao"].max()))
    ufs = st.session_state.get("ufs", [])
    modalidades = st.session_state.get("modalidades", [])
    recorte = dados.filtrar(base, ufs, modalidades)
    return Contexto(base, recorte, recorte[recorte["ano_avaliacao"] == ano], ano, ufs, modalidades)


def exigir_dados(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Nenhuma operadora avaliada com esses filtros. Tente outro ano, estado ou modalidade.")
        st.stop()


def br(valor: float, casas: int = 3, sinal: bool = False) -> str:
    texto = f"{valor:{'+' if sinal else ''},.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def abertura(manchete: str, apoio: str) -> None:
    st.html(f'<h1 class="manchete">{escape(manchete)}</h1><p class="apoio">{escape(apoio)}</p>')


def titulo(texto: str, nota: str = "") -> None:
    extra = f'<p class="nota">{escape(nota)}</p>' if nota else ""
    st.html(f'<h2 class="titulo">{escape(texto)}</h2>{extra}')


def indicadores(itens: list[tuple[str, str, str]]) -> None:
    """Cada item é (rótulo, valor, observação)."""
    st.html('<div class="kpis">' + "".join(
        f'<div class="kpi"><span>{escape(r)}</span><strong>{escape(v)}</strong>'
        f'<span>{escape(o) or "&nbsp;"}</span></div>' for r, v, o in itens) + "</div>")


def mostrar(fig: go.Figure, altura: int, direita: int = 12, **opcoes):
    fig.update_layout(
        height=altura, margin=dict(l=4, r=direita, t=8, b=4), separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TINTA_2, size=13), bargap=0.45,
        hoverlabel=dict(bgcolor="white", bordercolor=GRADE, font_color=TINTA),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
    fig.update_xaxes(automargin=True, zeroline=False)
    fig.update_yaxes(automargin=True, zeroline=False)
    return st.plotly_chart(fig, theme=None, width="stretch",
                           config={"displayModeBar": False, "scrollZoom": False}, **opcoes)


def barras(df: pd.DataFrame, coluna: str, destaque: str | None = None) -> go.Figure:
    """Barras horizontais: uma em destaque, o resto neutro."""
    fig = go.Figure(go.Bar(
        x=df["media"], y=df[coluna], orientation="h",
        marker=dict(color=[VERDE if v == destaque else NEUTRO for v in df[coluna]], cornerradius=4),
        text=[br(v) for v in df["media"]], textposition="outside", textfont_color=TINTA,
        cliponaxis=False, customdata=df["operadoras"],
        hovertemplate="%{y}<br>Média: %{x:.3f}<br>Operadoras: %{customdata}<extra></extra>"))
    fig.update_xaxes(range=[0, 1.25], visible=False)
    fig.update_yaxes(type="category", ticksuffix="  ")
    return fig


def evolucao(serie: pd.DataFrame, nome: str, referencia: pd.DataFrame | None = None,
             nome_ref: str = "", ano: int | None = None) -> go.Figure:
    fig = go.Figure()
    if referencia is not None:
        fig.add_scatter(x=referencia["ano_avaliacao"], y=referencia["media"], name=nome_ref,
                        mode="lines", line=dict(color=NEUTRO, width=2), hovertemplate="%{y:.3f}")
    fig.add_scatter(x=serie["ano_avaliacao"], y=serie["media"], name=nome, mode="lines+markers",
                    line=dict(color=VERDE, width=2.5), marker_size=8, hovertemplate="%{y:.3f}")
    ponto = serie[serie["ano_avaliacao"] == ano]
    if len(ponto):
        fig.add_scatter(x=ponto["ano_avaliacao"], y=ponto["media"], mode="markers+text",
                        marker=dict(size=14, color=PETROLEO, line=dict(color="white", width=2)),
                        text=[br(ponto["media"].iloc[0])], textposition="top center",
                        textfont=dict(color=TINTA, size=14), showlegend=False, hoverinfo="skip")
    fig.add_vline(x=2015.5, line=dict(color=NEUTRO, width=1, dash="dot"))
    fig.add_annotation(x=2015.5, y=0.03, yref="paper", text="nova metodologia", showarrow=False,
                       xanchor="left", xshift=6, yanchor="bottom", font_color=TINTA_2)
    fig.update_layout(hovermode="x unified", showlegend=referencia is not None)
    fig.update_xaxes(dtick=1, showgrid=False, range=[2011.5, max(2025, serie["ano_avaliacao"].max()) + .5])
    fig.update_yaxes(range=[0, 1.05], tickvals=[0, .25, .5, .75, 1], gridcolor=GRADE, tickformat=".2f")
    return fig
