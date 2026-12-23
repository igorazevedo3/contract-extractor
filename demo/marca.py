"""Ponto único de troca de marca, junto com as cores no topo do case.css, o .streamlit/config.toml e o logo."""

from base64 import b64encode
from pathlib import Path

NOME = 'Contract Extractor'
EMPRESA = 'IAMV Consulting'
ASSINATURA = f'Igor Vaz · {EMPRESA}'
SITE = 'https://lp.iamv-consulting.com.br/'
LINKEDIN = 'https://www.linkedin.com/in/igor-vaz/'
REPOSITORIO = 'https://github.com/igorazevedo3/contract-extractor'
LOGO = 'data:image/png;base64,' + b64encode((Path(__file__).parent / 'logo-iamv.png').read_bytes()).decode()


def arquivo(caminho):
    return f'{REPOSITORIO}/blob/main/{caminho}'
