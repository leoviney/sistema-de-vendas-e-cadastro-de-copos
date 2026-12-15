import streamlit as st

from site_catalogo import main


paginas = [
    st.Page(main, title="Catálogo", icon="🥤", default=True),
    st.Page(
        "app_pages/painel_da_loja.py",
        title="Painel da loja",
        icon="📋",
    ),
]
st.navigation(paginas).run()
