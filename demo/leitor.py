"""Leitor de contratos, em /demo. Na demo pública, ler um contrato novo exige a chave de quem visita.

DEMO_LOCAL=1 usa a chave do ambiente, para rodar na própria máquina.
"""

import os
from html import escape

import pandas as pd
import streamlit as st

import chave
import conversa as cv
import marca
from revisao import Contrato, Revisao, carregar, comparacao
from extrator import pipeline

LOCAL = os.environ.get('DEMO_LOCAL') == '1'
S = st.session_state
ALTURA = 500
CRIAR_CHAVE = 'https://platform.openai.com/api-keys'

st.set_page_config(layout='wide')
st.html('''<style>
.stMainBlockContainer{padding-top:0;padding-bottom:2rem}
/* A hospedagem põe uma barra (Fork, GitHub, menu) por cima do topo, e ela engole os cliques. */
.stAppHeader{display:none}
[class*="st-key-onde_"] button{color:#255CA6;text-decoration:underline}
.st-key-topo{background:#0E1D38;box-shadow:0 0 0 100vmax #0E1D38;clip-path:inset(0 -100vmax);padding:16px 0}
.st-key-topo .nome{display:flex;gap:12px;align-items:center;color:#fff;font:800 1.25rem Montserrat,sans-serif}
.st-key-topo img{width:40px;height:40px;border-radius:6px}
.st-key-topo [role="status"]{color:#CBD5E6}
.st-key-topo [data-testid="stPageLink-NavLink"]{min-height:44px;background:none}
.st-key-topo [data-testid="stPageLink-NavLink"] p{color:#fff;margin:0;text-decoration:underline}
.st-key-topo button{background:transparent;color:#fff;border-color:#5A6E94;min-height:44px}
.st-key-topo button:hover{color:#fff;border-color:#F48A3E}
.st-key-topo label{min-height:44px;align-items:center}
.st-key-topo label p{color:#fff;font-weight:600;margin:0}
.st-key-topo [data-testid^="stTooltip"] svg{color:#CBD5E6!important;stroke:#CBD5E6!important}
.st-key-topo label>div:first-of-type{background:#5A6E94}
.st-key-topo label:has(input:checked)>div:first-of-type{background:#C2601A}
button:focus-visible,a:focus-visible{outline:3px solid #F48A3E;outline-offset:2px}
</style>''')


def paragrafo(texto, estilo=''):
    # Texto de contrato nunca passa por markdown: `$` e `*` mudariam o conteúdo.
    st.html(f'<p style="margin:0;overflow-wrap:anywhere;{estilo}">{escape(texto)}</p>')


def abrir(contrato, fala, nota=None):
    S.contrato, S.revisao, S.form, S.pulo, S.subir = contrato, Revisao(contrato), False, 0, True
    S.msgs = [{'de': 'voce', 'paras': [fala]}, *cv.abertura(contrato.ficha)]
    if nota:
        S.msgs[1]['paras'].append(nota)
    S.foco = S.msgs[-1]['foco']


def abrir_exemplo(caso, titulo):
    abrir(carregar(caso, titulo), f'Quero ver: {titulo.lower() if caso != "D09" else titulo}.')


def abrir_pelo_link():
    """Atende os links da apresentação e do README. O pedido sai do endereço para não se repetir."""
    pedido = st.query_params.to_dict()
    if not pedido:
        return
    st.query_params.clear()
    titulos = {caso: titulo for caso, titulo, _ in cv.CARTOES}
    if pedido.get('exemplo') in titulos:
        abrir_exemplo(pedido['exemplo'], titulos[pedido['exemplo']])
    if 'tecnico' in pedido:
        S.tecnico = True
    if 'chave' in pedido:
        sair()
        S.pedir_chave = True


def sair():
    for k in ('contrato', 'revisao', 'msgs', 'foco', 'form', 'pulo', 'subir'):
        S.pop(k, None)
    # O formulário volta à tela agora, e só um valor gravado nesta execução chega ao navegador.
    S.texto = ''
    if 'chave' in S:
        S.chave = S.chave


def dizer(fala, *respostas):
    S.msgs += [{'de': 'voce', 'paras': [fala]}, *respostas]
    S.foco, S.form = respostas[-1].get('foco', []), False


def perguntar(chave):
    dizer(cv.PERGUNTAS[chave], cv.responder(chave, S.revisao.ficha, S.revisao.alteracoes))


def decidir(campo, valor, frase):
    erro = S.revisao.corrigir(campo, valor, frase)
    if erro:
        dizer(f'O valor certo é {valor}.', {'de': 'ia', 'paras': [f'Não registrei. {erro}'], 'foco': [campo]})
        return
    respostas = [{'de': 'ia', 'foco': [campo], 'citas': [{'rotulo': valor, 'texto': frase}], 'paras': [
        f'Certo. Conferi que {valor} está escrito nesta frase e registrei a escolha como sua.',
        'Vale confirmar com a outra parte, porque o texto continua com valores diferentes.']}]
    if cv.opcoes(S.revisao.ficha)[0]:
        respostas.append(cv.decisao(S.revisao.ficha))
    dizer(f'O valor certo é {valor}.', *respostas)


def adiar(campo):
    dizer('Ainda não sei.', {'de': 'ia', 'foco': [campo], 'paras': [
        'Tudo bem. O valor fica em aberto e o resumo sai marcado como "precisa de revisão". '
        'Você pode decidir depois.']})


def retomar():
    dizer('Quero decidir o valor.', cv.decisao(S.revisao.ficha))


def desfazer():
    S.revisao.desfazer()
    respostas = [{'de': 'ia', 'paras': ['Pronto. Voltei à leitura original.']}]
    if cv.opcoes(S.revisao.ficha)[0]:
        respostas.append(cv.decisao(S.revisao.ficha))
    dizer('Desfazer alterações', *respostas)


def mostrar(alvos):
    S.foco, S.pulo = alvos, S.pulo + 1


def formulario(aberto):
    S.form, S.erro = aberto, None


def corrigir():
    campo, frase, valor = S.campo, S.frase, S.valor
    S.erro = S.revisao.corrigir(campo, valor, frase)
    if S.erro is None:
        novo = cv.formatar(campo, S.revisao.ficha['campos'][campo]['valor'])
        rotulo = cv.ROTULOS[campo]
        dizer(f'{rotulo}: {novo}', {'de': 'ia', 'foco': [campo], 'citas': [{'rotulo': rotulo, 'texto': frase}],
              'paras': ['Corrigido. A frase que você escolheu confirma o valor, e a alteração ficou registrada como sua.']})


def ler_contrato():
    S.erro_local = None
    pdf, texto = S.pdf, S.texto.strip()
    if bool(pdf) == bool(texto):
        S.erro_local = 'Cole o texto ou anexe um PDF. Use só um dos dois.'
    elif not LOCAL:
        S.erro_local = chave.problema(S.chave.strip())
    elif not os.environ.get('OPENAI_API_KEY'):
        S.erro_local = 'Falta a chave da OpenAI. Defina OPENAI_API_KEY antes de abrir a demo. Nada foi cobrado.'
    entrada = pdf.getvalue() if pdf else S.texto
    if not S.erro_local and not LOCAL and chave.longo(entrada):
        S.erro_local = 'Este contrato passa de 100 mil letras. Envie um menor ou só um trecho. Nada foi enviado.'
    if S.erro_local:
        return
    with st.spinner('Lendo o contrato...'):
        r = pipeline.extrair(entrada, 'few-shot') if LOCAL else chave.extrair(entrada, S.chave.strip())
    if r.final is None:
        S.erro_local = cv.erro_leitura(r)
        return
    custo = 'custo desconhecido' if r.custo_usd is None else f'US$ {cv.numero(r.custo_usd, 4)}'
    abrir(Contrato.novo(pdf.name if pdf else 'Seu contrato', entrada, r.final, r.model_dump()),
          'Leia o meu contrato.', f'Custo desta leitura: {custo}.')


def inicio():
    _, meio, _ = st.columns([1, 5, 1])
    with meio:
        st.title('Entenda um contrato em um minuto', anchor=False)
        paragrafo('Eu leio o contrato, mostro quem, quanto, até quando e quais riscos, e aponto a frase que '
                  'comprova cada resposta. Quando o texto é ambíguo, quem decide é você.', 'font-size:1.15rem')
        if LOCAL:
            envio()
        st.subheader('Ou veja um exemplo' if LOCAL else 'Escolha um contrato para começar', anchor=False)
        for par in (cv.CARTOES[:2], cv.CARTOES[2:]):
            for coluna, (caso, titulo, texto) in zip(st.columns(2), par):
                with coluna.container(border=True):
                    st.button(titulo, key=f'caso_{caso}', on_click=abrir_exemplo, args=(caso, titulo), width='stretch')
                    paragrafo(texto)
        if not LOCAL:
            with st.expander('Ler um contrato seu, com a sua chave da OpenAI', expanded=S.get('pedir_chave', False)):
                envio()
        st.caption('Os exemplos são contratos fictícios. As leituras dos exemplos foram feitas por IA e gravadas; nada é enviado '
                   f'à IA ao abri-los. Isto não é parecer jurídico. {marca.ASSINATURA}.')


def envio():
    # Só o formulário envia a chave de quem navega pelo teclado: o Tab para no botão de mostrar, dentro do campo,
    # e o Streamlit entende que a pessoa ainda não saiu dele.
    with st.form('envio', border=LOCAL, enter_to_submit=False):
        if LOCAL:
            st.subheader('Envie um contrato para eu ler', anchor=False)
        st.caption('Use só contratos públicos ou fictícios. O texto é enviado à OpenAI com a sua chave. Uma leitura '
                   'custa cerca de US\\$ 0,006, e contratos longos custam mais.')
        if not LOCAL:
            st.text_input('Chave da OpenAI', key='chave', type='password', placeholder='sk-…', autocomplete='off')
            st.caption('A chave e o contrato ficam só na memória desta sessão e somem ao recarregar a página. '
                       f'[Crie uma chave]({CRIAR_CHAVE}) só para o teste, com validade e limite de gasto, e revogue no fim.')
        st.text_area('Cole o texto do contrato', key='texto', height=140)
        st.file_uploader('Ou anexe um PDF', type='pdf', key='pdf', max_upload_size=10 if LOCAL else 5)
        st.form_submit_button('Ler contrato', type='primary', on_click=ler_contrato)
        if S.get('erro_local'):
            st.error(S.erro_local)


def mensagem(i, m, ultima_decisao, ultimo_resumo):
    ficha = S.revisao.ficha
    with st.chat_message('user' if m['de'] == 'voce' else 'assistant'):
        for p in m['paras']:
            paragrafo(p)
        for j, f in enumerate(m.get('fatos', [])):
            with st.container(horizontal=True, vertical_alignment='center', gap='small'):
                st.html(f'<div style="display:flex;flex-wrap:wrap;gap:0 12px;overflow-wrap:anywhere">'
                        f'<span style="flex:0 0 105px;opacity:.75">{escape(f["rotulo"])}</span>'
                        f'<strong style="flex:1 1 150px">{escape(f["valor"])}</strong></div>')
                if f['mostrar']:
                    st.button('onde está', key=f'onde_{i}_{j}', type='tertiary', on_click=mostrar,
                              args=(f['mostrar'],), help=f'Mostrar no contrato: {f["rotulo"]}')
        for c in m.get('citas', []):
            st.html(f'<div style="background:#F5E9D7;color:#14284C;border-radius:12px;padding:12px 16px">'
                    f'<strong>{escape(c["rotulo"])}</strong><br>“{escape(c["texto"])}”</div>')
        campo, valores = cv.opcoes(ficha)
        if i == ultima_decisao and campo:
            for v in valores:
                frase = cv.frase_do_valor(S.contrato, campo, v)
                st.button(v, key=f'opcao_{i}_{v}', on_click=decidir, args=(campo, v, frase), width='stretch')
                paragrafo(f'“{frase}”' if frase else 'Veja o trecho marcado no contrato.', 'font-size:.9rem;opacity:.8')
            st.button('Ainda não sei', key=f'adiar_{i}', on_click=adiar, args=(campo,), width='stretch')
        if i == ultimo_resumo:
            st.download_button('Baixar resumo', cv.resumo_txt(S.contrato.nome, ficha, S.revisao.alteracoes),
                               'resumo-contrato.txt', 'text/plain', on_click='ignore')


def correcao():
    with st.chat_message('assistant'):
        paragrafo('Vamos corrigir. Você indica a frase e eu confiro se ela sustenta o novo valor.')
        st.selectbox('O que está errado?', list(S.revisao.ficha['campos']), key='campo', format_func=cv.ROTULOS.get)
        st.selectbox('Qual frase do contrato mostra o certo?', S.contrato.frases(), index=None, key='frase',
                     placeholder='Escolha uma frase')
        st.text_input('Qual é o valor certo?', key='valor', help='Escreva como aparece na frase escolhida.')
        if S.get('erro'):
            st.error(S.erro)
        with st.container(horizontal=True):
            st.button('Conferir e corrigir', type='primary', on_click=corrigir)
            st.button('Cancelar', type='tertiary', on_click=formulario, args=(False,))


def coluna_conversa():
    # A decisão só aparece enquanto é a última fala; depois, volta por "Decidir o valor".
    ultima = len(S.msgs) - 1
    decisao = ultima if S.msgs[-1].get('decisao') else None
    with st.container(height=ALTURA, border=False, autoscroll=True, key='conversa'):
        for i, m in enumerate(S.msgs):
            mensagem(i, m, decisao, ultima if m.get('resumo') else None)
        if S.form:
            correcao()
    st.caption('Escolha uma pergunta')
    with st.container(horizontal=True, gap='small'):
        if decisao is None and cv.opcoes(S.revisao.ficha)[0]:
            st.button('Decidir o valor', type='primary', on_click=retomar)
        for pergunta, texto in cv.PERGUNTAS.items():
            st.button(texto, on_click=perguntar, args=(pergunta,))
        st.button('Corrigir algo', on_click=formulario, args=(True,))
        if S.revisao.alteracoes:
            st.button('Desfazer alterações', on_click=desfazer)


def painel_contrato():
    with st.container(height=ALTURA, border=True, key='contrato_texto'):
        st.html(cv.contrato_html(S.contrato, cv.destaques(S.revisao.ficha, S.foco), S.tecnico))
    # Script fixo, sem dado do contrato: rola até a marca. Só "onde está" e um contrato novo movem a página.
    st.html(f'''<script>/* {len(S.msgs)}.{S.pulo} */ (() => {{
        const marca = document.querySelector('.st-key-contrato_texto mark');
        const caixa = document.querySelector('.st-key-contrato_texto');
        if ({'true' if S.pop('subir', False) else 'false'})
            document.querySelector('[data-testid="stMain"]').scrollTop = 0;
        if (marca) {{
            let alvo = marca.parentElement;
            while (alvo && alvo.scrollHeight <= alvo.clientHeight + 1) alvo = alvo.parentElement;
            if (alvo && caixa.parentElement.contains(alvo))
                alvo.scrollTop += marca.getBoundingClientRect().top - alvo.getBoundingClientRect().top - 100;
            if ({'true' if S.pulo != S.get('pulo_visto', 0) else 'false'})
                marca.scrollIntoView({{block: 'nearest'}});
        }} }})();</script>''', unsafe_allow_javascript=True)
    S.pulo_visto = S.pulo


def painel_comparacao():
    st.write('Três formas de pedir a mesma leitura ao mesmo modelo, neste contrato. Média de duas execuções.')
    st.table(pd.DataFrame([{
        'Técnica': c['tecnica'], 'Acertos': f'{c["acertos"]}/{c["esperados"]}',
        'Custo (US$)': cv.numero(c['custo_usd'], 4), 'Tempo (s)': cv.numero(c['segundos'], 1),
    } for c in comparacao(S.contrato.caso)]).set_index('Técnica'))
    st.write('**Nos 12 contratos de desenvolvimento:** zero-shot e few-shot passaram em todos os limites nas duas '
             'repetições. CoT foi reprovado em uma, por confirmar um título de cláusula como objeto. Few-shot foi '
             'escolhido pelo menor custo médio, US\\$ 0,0032.')
    st.write('**Em 8 contratos inéditos:** as três técnicas foram reprovadas. Few-shot acertou 106 de 124 campos, com '
             '4 erros críticos. As regras recusaram respostas certas escritas de um jeito que elas não conheciam.')


def painel_etapas():
    nomes = {'extracao': 'Leitura e extração', 'busca': 'Busca de evidências', 'correcao': 'Correção'}
    x = S.contrato.execucao

    def valor(v, casas):
        return 'desconhecido' if v is None else cv.numero(v, casas)

    st.write('As regras encontraram uma divergência. O modelo buscou evidências e tentou corrigir, em uma única rodada.'
             if len(x['eventos']) > 1 else 'A primeira leitura não precisou de rodada de correção.')
    st.table(pd.DataFrame([{
        'Etapa': nomes.get(e['etapa'], e['etapa']), 'Tokens de entrada': valor(e['entrada'], 0),
        'Tokens de saída': valor(e['saida'], 0), 'Custo (US$)': valor(e['custo_usd'], 4),
        'Tempo (s)': valor(e['latencia_ms'] / 1000, 1),
    } for e in x['eventos']]).set_index('Etapa'))
    st.write(f'Total: US\\$ {valor(x["custo_usd"], 4)} em {valor(x["final_ms"] / 1000, 1)} s, com few-shot e gpt-5.4-mini.')


def painel_regras():
    st.write('O modelo só propõe. Estas regras em código decidem o que é confirmado.')
    for nome, resultado, texto in cv.regras(S.revisao.ficha, S.revisao.alteracoes):
        with st.container(border=True):
            paragrafo(f'{nome}: {resultado}', 'font-weight:600')
            paragrafo(texto)


def painel_json():
    st.write('Ficha estruturada, com situação e evidência de cada campo. Muda junto com as suas decisões.')
    st.download_button('Baixar JSON', S.revisao.exportar(), 'ficha.json', 'application/json', on_click='ignore')
    st.json(S.revisao.exportar())


def coluna_contrato():
    if not S.tecnico:
        paragrafo(S.contrato.nome, 'font-weight:600')
        painel_contrato()
        return
    paineis = {'Contrato': painel_contrato, 'Comparação': painel_comparacao, 'Etapas': painel_etapas,
               'Regras': painel_regras, 'JSON': painel_json}
    if not S.contrato.caso:
        del paineis['Comparação']
    for aba, painel in zip(st.tabs(list(paineis)), paineis.values()):
        with aba:
            painel()


abrir_pelo_link()
if 'contrato' in S and 'chave' in S:
    # Com o contrato aberto, o campo sai da tela e o Streamlit descartaria a chave.
    S.chave = S.chave
with st.container(key='topo', horizontal=True, vertical_alignment='center'):
    st.html(f'<div class="nome"><img src="{marca.LOGO}" alt="{marca.EMPRESA}">Leitor de contratos</div>')
    st.page_link('case.py', label='Sobre o case')
    if 'contrato' in S:
        st.html(f'<span role="status" style="font-weight:600">{escape(cv.situacao(S.revisao.ficha))}</span>',
                width='content')
        st.button('Trocar contrato', on_click=sair)
    st.toggle('Modo técnico', key='tecnico', help='Mostra comparação de prompts, etapas, regras e JSON de cada contrato.')

if 'contrato' in S:
    esquerda, direita = st.columns([54, 46], gap='large')
    with esquerda:
        coluna_conversa()
    with direita:
        coluna_contrato()
else:
    inicio()
