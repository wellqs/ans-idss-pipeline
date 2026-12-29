import json
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import comum
import dados
from comum import br


@st.cache_data
def mapa_do_brasil() -> dict:
    return json.loads((Path(__file__).parents[1] / "estados.geojson").read_text(encoding="utf-8"))


def ao_clicar(chave: str) -> None:
    pontos = st.session_state[chave].selection.points
    if pontos:
        uf = pontos[0]["location"]
        # Clicar no estado já escolhido limpa o filtro.
        st.session_state["ufs"] = [] if st.session_state.get("ufs") == [uf] else [uf]


ctx = comum.contexto()
# O mapa mostra o país inteiro: aqui o filtro de estado serve só para destacar.
todos = dados.filtrar(ctx.base[ctx.base["ano_avaliacao"] == ctx.ano], [], ctx.modalidades)
comum.exigir_dados(todos)
geo = mapa_do_brasil()
nomes = {f["id"]: f["properties"]["nome"] for f in geo["features"]}
ufs = dados.por_grupo(todos[todos["uf"].isin(nomes)], "uf")
comparaveis = ufs[ufs["operadoras"] >= dados.MINIMO]

if len(comparaveis) > 1:
    frase = f"{nomes[comparaveis['uf'].iloc[-1]]} tem a maior média do país em {ctx.ano}"
else:
    frase = f"As médias por estado em {ctx.ano}"
comum.abertura(frase, f"Entre estados com {dados.MINIMO} operadoras ou mais. "
                      "Vale o estado da sede, não onde o plano atende.")

esq, dir_ = st.columns([3, 2])
with esq, st.container(key="cartao_mapa"):
    comum.titulo("Mapa das médias", "Clique em um estado para filtrar o painel. Clique de novo para limpar.")
    fig = go.Figure()
    fig.add_choroplethmap(geojson=geo, locations=list(nomes), z=[0] * len(nomes), showscale=False,
                       colorscale=[[0, "#e9eef0"], [1, "#e9eef0"]], hoverinfo="skip",
                       marker_line=dict(color="white", width=1))
    fig.add_choroplethmap(
        geojson=geo, locations=ufs["uf"], z=ufs["media"],
        colorscale=[[0, "#d3eee7"], [0.5, "#4dbba4"], [1, "#0b5f52"]],
        marker_line=dict(color="white", width=1),
        colorbar=dict(orientation="h", thickness=10, len=0.6, y=-0.04, tickformat=".2f", outlinewidth=0),
        customdata=[[nomes[u], n] for u, n in zip(ufs["uf"], ufs["operadoras"])],
        hovertemplate="%{customdata[0]}<br>Média: %{z:.3f}<br>Operadoras: %{customdata[1]}<extra></extra>",
        selected_marker_opacity=1, unselected_marker_opacity=1)
    escolhidos = [u for u in ctx.ufs if u in nomes]
    if escolhidos:
        fig.add_choroplethmap(geojson=geo, locations=escolhidos, z=[0] * len(escolhidos), showscale=False,
                           colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], hoverinfo="skip",
                           marker_line=dict(color=comum.LARANJA, width=3))
    # "white-bg" é só um fundo branco: o mapa não baixa nada da internet.
    fig.update_layout(map=dict(style="white-bg", center=dict(lat=-14.6, lon=-54.2), zoom=2.75))
    fig.update_layout(dragmode="pan")
    # A chave muda com o filtro para o mapa não guardar a seleção anterior.
    chave = "mapa_" + "_".join(ctx.ufs)
    comum.mostrar(fig, 520, key=chave, on_select=lambda: ao_clicar(chave), selection_mode="points")

with dir_, st.container(key="cartao_estados"):
    if len(escolhidos) == 1 and escolhidos[0] in set(ufs["uf"]):
        uf = escolhidos[0]
        linha = ufs[ufs["uf"] == uf].iloc[0]
        comum.titulo(nomes[uf], f"Média {br(linha['media'])}, com {linha['operadoras']} operadora(s) avaliada(s)")
        por_mod = dados.por_grupo(todos[todos["uf"] == uf], "modalidade")
        comum.mostrar(comum.barras(por_mod, "modalidade", por_mod["modalidade"].iloc[-1]),
                      40 + 44 * len(por_mod))
        difer = linha["media"] - todos["nota_geral"].mean()
        st.markdown(f"Fica **{br(abs(difer))} {'acima' if difer >= 0 else 'abaixo'}** da média do Brasil.")
    elif comparaveis.empty:
        st.info(f"Nenhum estado com {dados.MINIMO} operadoras ou mais neste recorte.")
    else:
        comum.titulo("Maiores médias", f"Estados com {dados.MINIMO} operadoras ou mais")
        topo = comparaveis.tail(12).assign(estado=lambda d: d["uf"].map(nomes))
        comum.mostrar(comum.barras(topo, "estado", topo["estado"].iloc[-1]), 40 + 40 * len(topo))
