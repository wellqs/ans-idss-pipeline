import streamlit as st

import comum

comum.abertura("Como os dados chegam até aqui", "Dados públicos, com regras abertas.")
with st.container(key="cartao_metodo"):
    st.markdown("""
**Origem.** Dados Abertos da ANS: histórico do IDSS e cadastro das operadoras ativas e canceladas.

**Caminho.** Um pipeline em Python baixa os arquivos e grava no PostgreSQL. O SQL limpa, tipa e
modela. Se um teste de qualidade falha, nada é publicado e a versão anterior continua valendo.

**O que observar ao interpretar**
- De 2009 a 2011 a ANS publica faixas, não notas. Por isso o painel começa em 2012.
- As dimensões do IDSS mudaram a partir de 2016. Compare períodos com cautela.
- Modalidade, estado e situação são os do cadastro atual, não os de cada ano.
- O estado é o da sede da operadora.
- Cancelada não quer dizer reprovada: inclui, por exemplo, incorporações.

Código em [github.com/wellqs/ans-idss-pipeline](https://github.com/wellqs/ans-idss-pipeline).
""")
