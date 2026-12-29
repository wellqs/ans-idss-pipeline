import streamlit as st

import comum
import dados
from comum import br

ctx = comum.contexto()
comum.exigir_dados(ctx.do_ano)

grupos = dados.por_grupo(ctx.do_ano, "modalidade")
serie = dados.por_ano(ctx.recorte)
anterior = serie.loc[serie["ano_avaliacao"] == ctx.ano - 1, "media"]
media = ctx.do_ano["nota_geral"].mean()
canceladas = (ctx.do_ano["situacao"] != "ativa").sum()

comum.abertura(dados.manchete(grupos, ctx.ano),
               "O IDSS é a nota da ANS para as operadoras. Vai de 0 a 1, e quanto maior, melhor.")
comum.indicadores([
    ("Média", br(media),
     f"{br(media - anterior.iloc[0], sinal=True)} em relação a {ctx.ano - 1}" if len(anterior) else ""),
    ("Mediana", br(ctx.do_ano["nota_geral"].median()), "metade está acima disso"),
    ("Operadoras avaliadas", br(len(ctx.do_ano), 0), f"em {ctx.ano}"),
    ("Hoje canceladas", f"{br(canceladas / len(ctx.do_ano) * 100, 0)}%",
     f"{br(canceladas, 0)} saíram do mercado depois"),
])

filtrado = bool(ctx.ufs or ctx.modalidades)
with st.container(key="cartao_evolucao"):
    comum.titulo("Como a média evoluiu")
    comum.mostrar(comum.evolucao(serie, "Seleção", dados.por_ano(ctx.base) if filtrado else None,
                                 "Brasil", ctx.ano), 300)

with st.container(key="cartao_modalidade"):
    comum.titulo(f"Média por modalidade em {ctx.ano}")
    comum.mostrar(comum.barras(grupos, "modalidade", grupos["modalidade"].iloc[-1]),
                  30 + 40 * len(grupos))
