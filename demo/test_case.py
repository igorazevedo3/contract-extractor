"""A apresentação do case: números que saem dos artefatos e links que existem."""

import re

import pytest
from streamlit.testing.v1 import AppTest

import conversa
import marca
import revisao
import versao  # noqa: F401  Sem ele, a página recarregaria os módulos que o teste usa.
from textos_case import TEXTOS

RAIZ = revisao.RAIZ


def abrir(idioma):
    at = AppTest.from_file('app.py', default_timeout=20)
    at.query_params['lang'] = idioma
    at.run()
    assert not at.exception
    return ' '.join(h.proto.body for h in at.get('html'))


def ancora(titulo):
    """Como o GitHub transforma um título em endereço."""
    return re.sub(r'[^\w\- ]', '', titulo.lower()).strip().replace(' ', '-')


@pytest.mark.parametrize('idioma', list(TEXTOS))
def test_endereco_principal_abre_na_apresentacao(idioma):
    tela, t = abrir(idioma), TEXTOS[idioma]
    for esperado in (t['destaque'], t['resultado'], t['avaliar'], t['usar'], marca.ASSINATURA, marca.SITE):
        assert esperado in tela
    contrato = revisao.carregar('D03')
    campo, valores = conversa.opcoes(contrato.ficha)
    assert len(valores) == 2
    for v in valores:
        assert v in tela and conversa.frase_do_valor(contrato, campo, v) in tela


def test_os_dois_idiomas_tem_os_mesmos_textos():
    pt, en = TEXTOS['pt'], TEXTOS['en']
    assert list(pt) == list(en) and all(pt.values()) and all(en.values())
    assert all(len(pt[k]) == len(en[k]) for k in pt if isinstance(pt[k], tuple))


@pytest.mark.parametrize('idioma', list(TEXTOS))
def test_links_levam_a_algo_que_existe(idioma):
    t = TEXTOS[idioma]
    for caminho in [t['guia'], *(c for c, _ in t['arquivos'])]:
        arquivo, _, secao = caminho.partition('#')
        titulos = re.findall(r'^#+ (.+)$', (RAIZ / arquivo).read_text(), re.M)
        assert not secao or secao in map(ancora, titulos)
