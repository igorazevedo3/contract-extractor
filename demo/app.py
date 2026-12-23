"""Entrada da demo. O endereço principal apresenta o case; o leitor de contratos fica em /demo."""

import sys
from pathlib import Path

import streamlit as st

# O Streamlit Cloud troca os arquivos sem reiniciar o Python. Sem isto, a página nova usa os módulos antigos.
versao = sys.modules.get('versao')
if versao is None or not versao.em_dia():
    demo = Path(__file__).resolve().parent
    for nome, modulo in list(sys.modules.items()):
        arquivo = getattr(modulo, '__file__', None)
        if nome.split('.')[0] == 'extrator' or (
                nome != '__main__' and arquivo and Path(arquivo).resolve().parent == demo):
            sys.modules.pop(nome, None)
    import versao  # noqa: F401

st.navigation([
    st.Page('case.py', title='Contract Extractor · IAMV Consulting', default=True),
    st.Page('leitor.py', title='Leitor de contratos', url_path='demo'),
], position='hidden').run()
