"""Radar IDSS: painel sobre a camada gold do PostgreSQL."""
import streamlit as st

import comum

st.set_page_config(page_title="Radar IDSS", page_icon="📊", layout="wide")
st.html(comum.CSS)

metodo = st.Page("paginas/metodo.py", title="Método", icon=":material/info:")
pagina = st.navigation([
    st.Page("paginas/visao_geral.py", title="Visão geral", icon=":material/dashboard:", default=True),
    st.Page("paginas/estados.py", title="Estados", icon=":material/map:"),
    st.Page("paginas/operadoras.py", title="Operadoras", icon=":material/search:"),
    st.Page("paginas/quem_saiu.py", title="Quem saiu", icon=":material/person_remove:"),
    metodo,
], position="hidden")

with st.sidebar:
    st.html('<p class="marca">Radar IDSS</p>'
            '<p class="submarca">Desempenho dos planos de saúde</p>')
    st.page_link("paginas/visao_geral.py", label="Visão geral", icon=":material/dashboard:")
    st.page_link("paginas/estados.py", label="Estados", icon=":material/map:")
    st.page_link("paginas/operadoras.py", label="Operadoras", icon=":material/search:")
    st.page_link("paginas/quem_saiu.py", label="Quem saiu", icon=":material/person_remove:")
    st.page_link("paginas/metodo.py", label="Método", icon=":material/info:")

# Os filtros ficam aqui, e não nas páginas, para continuarem valendo ao navegar.
# Reatribuir evita que o Streamlit descarte os valores na página sem filtros.
for chave in ("ano", "ufs", "modalidades"):
    if chave in st.session_state:
        st.session_state[chave] = st.session_state[chave]
if pagina != metodo:
    comum.filtros(comum.base_ou_aviso())
pagina.run()
