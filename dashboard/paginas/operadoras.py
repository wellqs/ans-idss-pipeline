import streamlit as st

import comum
import dados
from comum import br

ctx = comum.contexto()
comum.exigir_dados(ctx.recorte)

nomes = (ctx.recorte.drop_duplicates("registro_operadora").sort_values("nome_exibicao")
         .set_index("registro_operadora")["nome_exibicao"])
comum.abertura("Encontre uma operadora", "Digite parte do nome ou o registro na ANS.")
registro = st.selectbox("Operadora", nomes.index, index=None, key="operadora",
                        format_func=lambda r: f"{nomes[r]} ({r})", placeholder="Buscar operadora")

if registro:
    historico = ctx.base[ctx.base["registro_operadora"] == registro].sort_values("ano_avaliacao")
    # Se ela não foi avaliada no ano escolhido, mostra a avaliação mais recente.
    no_ano = historico[historico["ano_avaliacao"] == ctx.ano]
    atual = (no_ano if len(no_ano) else historico).iloc[-1]
    ano = int(atual["ano_avaliacao"])
    pares = ctx.base[ctx.base["ano_avaliacao"] == ano]
    da_modalidade = pares[pares["modalidade"] == atual["modalidade"]]

    def posicao(df):
        return f"{br((df['nota_geral'] > atual['nota_geral']).sum() + 1, 0)}º"

    if ano != ctx.ano:
        st.info(f"Sem nota em {ctx.ano}. Mostrando a avaliação mais recente, de {ano}.")
    difer = atual["nota_geral"] - da_modalidade["nota_geral"].mean()
    comum.indicadores([
        (f"Nota em {ano}", br(atual["nota_geral"]),
         f"{br(abs(difer))} {'acima' if difer >= 0 else 'abaixo'} da modalidade"),
        ("Posição no Brasil", posicao(pares), f"entre {br(len(pares), 0)}"),
        ("Posição na modalidade", posicao(da_modalidade), f"entre {br(len(da_modalidade), 0)}"),
        ("Situação hoje", atual["situacao"].capitalize(), f"{atual['modalidade']}, {atual['uf']}"),
    ])
    with st.container(key="cartao_historico"):
        comum.titulo(f"{atual['nome_exibicao']} e a média da modalidade")
        modalidade = ctx.base[ctx.base["modalidade"] == atual["modalidade"]]
        comum.mostrar(comum.evolucao(dados.por_ano(historico), "Operadora",
                                     dados.por_ano(modalidade), atual["modalidade"], ano), 320)

with st.container(key="cartao_ranking"):
    comum.titulo(f"Ranking em {ctx.ano}", "Posição dentro dos filtros escolhidos. Empates dividem a posição.")
    if ctx.do_ano.empty:
        st.info("Nenhuma operadora avaliada neste ano com esses filtros.")
    else:
        tabela = dados.ranking(ctx.do_ano)[
            ["posicao", "nome_exibicao", "modalidade", "uf", "situacao", "nota_geral"]]
        st.dataframe(
            tabela, hide_index=True, width="stretch", height=430, column_config={
                "posicao": st.column_config.NumberColumn("Posição", width=75),
                "nome_exibicao": st.column_config.TextColumn("Operadora", width=310),
                "modalidade": st.column_config.TextColumn("Modalidade", width=170),
                "uf": st.column_config.TextColumn("UF", width=50),
                "situacao": st.column_config.TextColumn("Hoje", width=85),
                "nota_geral": st.column_config.ProgressColumn("Nota", width=130, min_value=0, max_value=1,
                                                              format="%.3f")})
        st.download_button("Baixar ranking (CSV)",
                           tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                           f"ranking_idss_{ctx.ano}.csv", "text/csv", icon=":material/download:")
