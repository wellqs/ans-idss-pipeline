import plotly.graph_objects as go
import streamlit as st

import comum
import dados
from comum import br

ctx = comum.contexto()
comum.exigir_dados(ctx.do_ano)
efeito = dados.efeito_canceladas(ctx.do_ano)
canceladas = int((ctx.do_ano["situacao"] != "ativa").sum())
ativas = ctx.do_ano[ctx.do_ano["situacao"] == "ativa"]
media = ctx.do_ano["nota_geral"].mean()
difer = ativas["nota_geral"].mean() - media if len(ativas) else 0

if canceladas and len(ativas) and abs(difer) >= 0.0005:
    frase = (f"Sem quem saiu do mercado, o setor pareceria "
             f"{'melhor' if difer > 0 else 'pior'} em {ctx.ano}")
else:
    frase = f"Quem foi avaliado em {ctx.ano} e saiu do mercado depois"
comum.abertura(frase, "Analisar só quem continua ativo distorce a média. "
                      "Esse erro se chama viés de sobrevivência.")
comum.indicadores([
    ("Média com todas", br(media), f"{br(len(ctx.do_ano), 0)} operadoras"),
    ("Média só com as ativas", br(ativas["nota_geral"].mean()) if len(ativas) else "sem ativas",
     f"{br(len(ativas), 0)} operadoras"),
    ("Hoje canceladas", br(canceladas, 0), f"{br(canceladas / len(ctx.do_ano) * 100, 0)}% das avaliadas"),
])

with st.container(key="cartao_efeito"):
    comum.titulo(f"O que muda em cada modalidade em {ctx.ano}")
    if not canceladas or efeito.empty:
        st.info("Não há o que comparar neste recorte. Escolha um ano mais antigo para ver a diferença.")
    else:
        fig = go.Figure()
        for linha in efeito.itertuples():
            fig.add_scatter(x=[linha.media, linha.media_ativas], y=[linha.modalidade] * 2, mode="lines",
                            line=dict(color="#cfdcde", width=3), showlegend=False, hoverinfo="skip")
        for coluna, n, nome, cor in [
                ("media", "operadoras", "Todas as avaliadas", comum.VERDE),
                ("media_ativas", "operadoras_ativas", "Só as que seguem ativas", comum.LARANJA)]:
            fig.add_scatter(x=efeito[coluna], y=efeito["modalidade"], name=nome, mode="markers",
                            marker=dict(color=cor, size=14, line=dict(color="white", width=2)),
                            customdata=efeito[n],
                            hovertemplate="%{y}<br>Média: %{x:.3f}<br>Operadoras: %{customdata}"
                                          f"<extra>{nome}</extra>")
        for linha in efeito.itertuples():
            fig.add_annotation(x=1, xref="paper", y=linha.modalidade, text=br(linha.diferenca, sinal=True),
                               showarrow=False, xanchor="left", xshift=10, font_color=comum.TINTA)
        fig.update_xaxes(gridcolor=comum.GRADE, tickformat=".2f")
        fig.update_yaxes(type="category", ticksuffix="  ")
        comum.mostrar(fig, 90 + 44 * len(efeito), direita=70)

with st.container(key="cartao_parcela"):
    comum.titulo("Parcela das avaliadas que hoje está cancelada",
                 "É a parte dos dados que some quando se usa só o cadastro das ativas.")
    parcela = dados.canceladas_por_ano(ctx.recorte)
    fig = go.Figure(go.Bar(
        x=parcela["ano_avaliacao"], y=parcela["parcela"],
        marker=dict(color=[comum.VERDE if a == ctx.ano else comum.NEUTRO for a in parcela["ano_avaliacao"]],
                    cornerradius=4),
        text=[f"{br(v * 100, 0)}%" for v in parcela["parcela"]], textposition="outside",
        textfont_color=comum.TINTA, cliponaxis=False, customdata=parcela["canceladas"],
        hovertemplate="%{x}: %{customdata} canceladas<extra></extra>"))
    fig.update_xaxes(dtick=1, showgrid=False)
    fig.update_yaxes(visible=False, range=[0, max(parcela["parcela"].max() * 1.15, 0.05)])
    comum.mostrar(fig, 260)
