"""Apresentação do case, no endereço principal. Os textos ficam em textos_case.py."""

from html import escape
from pathlib import Path

import streamlit as st

import conversa as cv
import marca
from revisao import carregar
from textos_case import TEXTOS

DEMO = 'leitor.py'


def bloco(titulo, texto, nivel=2):
    return f'<h{nivel}>{titulo}</h{nivel}><p>{texto}</p>'


def externo(endereco, texto, classe=''):
    return f'<a class="{classe}" href="{escape(endereco)}" target="_blank" rel="noopener">{texto}</a>'


def prova(t):
    """Sai da leitura gravada, e não de um texto escrito à mão."""
    contrato = carregar('D03')
    campo, valores = cv.opcoes(contrato.ficha)
    frases = ''.join(f'<blockquote lang="pt-BR"><b>{escape(v)}</b>“{escape(cv.frase_do_valor(contrato, campo, v))}”'
                     '</blockquote>' for v in valores)
    return (f'<div class="lp prova"><h2>{t["prova"]}</h2><p class="pergunta-do-case">{t["duvida"]}</p>{frases}'
            f'<p class="apoio">{t["fonte"]}</p></div>')


idioma = st.query_params.get('lang', '')
if idioma not in TEXTOS:
    idioma = 'pt' if (st.context.locale or 'pt').lower().startswith('pt') else 'en'
t = TEXTOS[idioma]

st.set_page_config(layout='wide')
st.html(Path(__file__).parent / 'case.css')

with st.container(key='lp-topo', horizontal=True, vertical_alignment='center'):
    st.html(f'<div class="lp marca"><img src="{marca.LOGO}" alt="{marca.EMPRESA}"><b>{marca.NOME}</b></div>')
    outro = 'en' if idioma == 'pt' else 'pt'
    st.page_link('case.py', label=outro.upper(), query_params={'lang': outro})

with st.container(key='lp-escura-heroi'):
    esquerda, direita = st.columns([1.35, 1], gap='large', vertical_alignment='center')
    with esquerda:
        st.html(f'<div class="lp heroi"><p class="etiqueta">{t["tipo"]}</p>'
                f'<h1>{t["titulo"]} <span>{t["destaque"]}</span></h1><p>{t["chamada"]}</p></div>')
        with st.container(key='lp-acoes', horizontal=True):
            with st.container(key='lp-botao-ver', width='content'):
                st.page_link(DEMO, label=t['ver'], query_params={'exemplo': 'D03'})
            with st.container(key='lp-vazado-ler', width='content'):
                st.page_link(DEMO, label=t['ler'], query_params={'chave': '1'})
        st.html(f'<div class="lp"><p class="apoio">{t["apoio"]}</p></div>')
    direita.html(prova(t))

with st.container(key='lp-branca-problema'):
    for coluna, partes in zip(st.columns(2, gap='large'), (t['problema'], t['solucao'])):
        coluna.html(f'<div class="lp">{bloco(*partes)}</div>')

with st.container(key='lp-clara-resultado'):
    numeros = ''.join(f'<div><dt>{texto}</dt><dd>{valor}</dd></div>' for valor, texto in t['numeros'])
    st.html(f'<div class="lp"><h2>{t["resultado"]}</h2><dl class="numeros">{numeros}</dl>'
            f'<div class="ressalva-do-case">{bloco(*t["leitura"], nivel=3)}'
            f'{externo(marca.arquivo("evals/README.md"), t["metodo"])}</div></div>')

with st.container(key='lp-branca-avaliar'):
    st.html(f'<div class="lp"><h2>{t["avaliar"]}</h2></div>')
    valor, engenharia = st.columns(2, gap='medium')
    with valor.container(key='lp-cartao-valor', height='stretch'):
        passos = ''.join(f'<li>{p}</li>' for p in t['passos'])
        st.html(f'<div class="lp">{bloco(*t["valor"], nivel=3)}<ol>{passos}</ol></div>')
        st.page_link(DEMO, label=t['sem_preco'], query_params={'exemplo': 'D06'})
        with st.container(key='lp-botao-abrir', width='content'):
            st.page_link(DEMO, label=t['abrir'], query_params={'exemplo': 'D03'})
    with engenharia.container(key='lp-cartao-engenharia', height='stretch'):
        st.html(f'<div class="lp">{bloco(*t["engenharia"], nivel=3)}</div>')
        st.page_link(DEMO, label=t['tecnico'], query_params={'exemplo': 'D03', 'tecnico': '1'})
        links = ''.join(externo(marca.arquivo(caminho), nome) for caminho, nome in t['arquivos'])
        st.html(f'<div class="lp links">{links}{externo(marca.REPOSITORIO, t["repositorio"], "contorno")}</div>')

with st.container(key='lp-clara-usar'):
    st.html(f'<div class="lp"><h2>{t["usar"]}</h2></div>')
    gratis, propria, maquina = st.columns(3, gap='large')
    for coluna, nome, pedido in ((gratis, 'gratis', None), (propria, 'chave', {'chave': '1'})):
        with coluna:
            titulo, texto, acao = t[nome]
            st.html(f'<div class="lp">{bloco(titulo, texto, nivel=3)}</div>')
            st.page_link(DEMO, label=acao, query_params=pedido)
    titulo, texto, acao = t['maquina']
    maquina.html(f'<div class="lp">{bloco(titulo, texto, nivel=3)}'
                 f'<div class="links">{externo(marca.arquivo(t["guia"]), acao)}</div></div>')

with st.container(key='lp-escura-rodape'):
    st.html(f'<div class="lp rodape-do-case"><div><p class="assinatura">{marca.ASSINATURA}</p>'
            f'<p>{t["papel"]}</p><p>{t["licenca"]}</p></div><div>{externo(marca.SITE, t["site"])}'
            f'{externo(marca.LINKEDIN, "LinkedIn")}{externo(marca.REPOSITORIO, "GitHub")}</div></div>')
