import hashlib
import json
import socket
import tomllib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import conversa
import revisao
from extrator.schema import Execucao, Ficha

AQUI = Path(__file__).resolve().parent
PARCELA = 'valor_parcela_centavos'
II = 'Durante toda a vigência, o preço mensal integral por todos os enlaces é de R$ 1.840,00.'
QUADRO = 'Mensalidade integral por todos os enlaces: R$ 1.480,00.'


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    def negar(*args, **kwargs):
        raise AssertionError('chamada de rede')

    monkeypatch.setenv('OPENAI_API_KEY', 'ficticia')
    monkeypatch.delenv('DEMO_LOCAL', raising=False)
    monkeypatch.setattr(socket.socket, 'connect', negar)
    monkeypatch.setattr(socket, 'getaddrinfo', negar)


def abrir(caso=None):
    at = AppTest.from_file('app.py', default_timeout=20).run()
    if caso:
        at.button(key=f'caso_{caso}').click().run()
    assert not at.exception
    return at


def clicar(at, rotulo):
    next(b for b in at.button if b.label == rotulo).click().run()
    assert not at.exception
    return at


def tela(at):
    partes = [e.value for g in (at.markdown, at.error, at.caption, at.title, at.subheader) for e in g]
    return '\n'.join(map(str, partes + [e.proto.body for e in at.html]))


# Revisão: as regras do extrator decidem o que entra na ficha.

@pytest.mark.parametrize('trecho,valor,centavos,paragrafo', [
    (II, 'R$ 1.840,00', 184000, 4), (QUADRO, '1.480,00', 148000, 2)])
def test_resolver_conflito_com_cada_preco(trecho, valor, centavos, paragrafo):
    c = revisao.carregar('D03')
    r = revisao.Revisao(c)
    assert r.corrigir(PARCELA, valor, trecho) is None
    assert r.ficha['campos'][PARCELA]['valor'] == centavos
    assert r.ficha['campos'][PARCELA]['evidencias'][0]['paragrafo'] == paragrafo
    assert r.ficha['estado'] == 'completo' and not r.ficha['pendencias']
    assert c.ficha['campos'][PARCELA]['valor'] is None


@pytest.mark.parametrize('campo,valor,trecho', [
    (PARCELA, 'R$ 9,00', II), (PARCELA, 'R$ 1.840,00', 'preço inventado de R$ 1.840,00'),
    (PARCELA, '', II), (PARCELA, 'R$ 1.840,00', ''), (PARCELA, 'mil reais', II),
    ('valor_total_centavos', 'R$ 1.840,00', II), ('inicio', '31/12/2026', 'Vigência: 01/07/2026 a 31/12/2026'),
    ('cnpj_contratante', '99.783.006/0001-40', 'Prestadora: Nódulo Âmbar Redes Ltda. | CNPJ 99.783.006/0001-40'),
])
def test_recusa_sem_apoio_nao_altera(campo, valor, trecho):
    r = revisao.Revisao(revisao.carregar('D03'))
    antes = json.dumps(r.ficha)
    assert r.corrigir(campo, valor, trecho)
    assert json.dumps(r.ficha) == antes and not r.alteracoes


def test_soma_e_datas_conferidas_de_novo():
    texto = ('Contratante: Lua Ltda.\nContratada: Sol S.A.\n\nVigência: 01/02/2027 a 31/03/2027.\n\n'
             'Preço total: R$ 300,00 em 3 parcelas mensais de R$ 100,00.\n\n'
             'Aditivo com parcela de R$ 90,00.\n\nO término em 05/01/2027 foi cogitado.')
    f = revisao.carregar('D01').ficha
    f = json.loads(json.dumps(f))
    for k, v in ((PARCELA, 10000), ('valor_total_centavos', 30000), ('inicio', '2027-02-01'), ('fim', '2027-03-31')):
        f['campos'][k]['valor'] = v
    r = revisao.Revisao(revisao.Contrato.novo('teste', texto, Ficha.model_validate(f)))
    assert 'total' in r.corrigir(PARCELA, 'R$ 90,00', 'Aditivo com parcela de R$ 90,00.')
    assert 'início' in r.corrigir('fim', '05/01/2027', 'O término em 05/01/2027 foi cogitado.')
    assert not r.alteracoes


def test_exportar_desfazer_e_gravacao_intacta():
    antes = hashlib.sha256(revisao.GRAVACAO.read_bytes()).hexdigest()
    r = revisao.Revisao(revisao.carregar('D03'))
    original = json.dumps(r.ficha)
    r.corrigir(PARCELA, 'R$ 1.840,00', II)
    saida = json.loads(r.exportar())
    assert Ficha.model_validate(saida['ficha']).estado == 'completo'
    (a,) = saida['alteracoes_humanas']
    assert (a['campo'], a['valor_anterior'], a['valor']) == (PARCELA, None, 184000)
    r.desfazer()
    assert json.dumps(r.ficha) == original and not r.alteracoes
    assert hashlib.sha256(revisao.GRAVACAO.read_bytes()).hexdigest() == antes == revisao.SHA_GRAVACAO


def test_gravacao_ou_documento_alterado_bloqueia(tmp_path, monkeypatch):
    copia = tmp_path / 'dev.json'
    copia.write_bytes(revisao.GRAVACAO.read_bytes() + b' ')
    monkeypatch.setattr(revisao, 'GRAVACAO', copia)
    revisao.campanha.cache_clear()
    with pytest.raises(ValueError):
        revisao.carregar('D01')
    monkeypatch.undo()
    revisao.campanha.cache_clear()
    monkeypatch.setattr(revisao, 'entrada', lambda caso: 'outro texto')
    with pytest.raises(ValueError):
        revisao.carregar('D01')


def test_casos_publicos_e_sinteticos():
    assert set(revisao.CASOS) == {'D01', 'D03', 'D06', 'D09'}
    for caso in revisao.CASOS:
        c = revisao.carregar(caso)
        assert json.loads((revisao.RAIZ / f'evals/dev/{caso}.json').read_bytes())['origem'] == 'sintetico'
        assert c.ficha['documento_id'] == hashlib.sha256(
            c.entrada if isinstance(c.entrada, bytes) else c.entrada.encode()).hexdigest()
        # Toda frase oferecida na correção precisa existir literalmente no contrato.
        assert all(revisao.localizados(c, f) for f in c.frases())


# Contrato na tela.

def test_destaque_escapa_html_e_marca_so_o_foco():
    f = revisao.carregar('D01').ficha
    c = revisao.Contrato.novo('x', '<script>alert(1)</script> & R$ 3.200,00 e R$ 3.200,00', Ficha.model_validate(f))
    html = conversa.contrato_html(c, ['R$ 3.200,00'], False)
    assert '<script>' not in html and '&lt;script&gt;' in html and '&amp;' in html
    assert html.count('<mark') == 2
    assert '<mark' not in conversa.contrato_html(c, [], False)


def test_pdf_mostra_pagina_no_modo_tecnico():
    c = revisao.carregar('D09')
    assert 'p. 1, linha 9' in conversa.contrato_html(c, [], True)
    assert 'linha 9' not in conversa.contrato_html(c, [], False)


def test_conversa_cobre_todas_as_fichas_gravadas():
    # O modo local pode trazer combinações de pendências fora dos quatro exemplos.
    for x in revisao.campanha()['execucoes']:
        ficha = Ficha.model_validate(x['execucao']['final'])
        c = revisao.Contrato.novo('x', revisao.entrada(x['caso']), ficha)
        falas = conversa.abertura(c.ficha) + [conversa.responder(p, c.ficha) for p in conversa.PERGUNTAS]
        texto = ' '.join(p for m in falas for p in m['paras'])
        assert 'None' not in texto and 'cnpj' not in texto
        for campo, v in c.ficha['campos'].items():
            if v['valor'] is not None and campo != 'periodicidade':
                assert '<mark' in conversa.contrato_html(c, conversa.destaques(c.ficha, [campo]), False)
        for f in (f for m in falas for f in m.get('fatos', []) if f['mostrar']):
            assert conversa.destaques(c.ficha, f['mostrar'])  # "onde está" sempre marca algo.
        campo, valores = conversa.opcoes(c.ficha)
        for v in valores:
            assert revisao.Revisao(c).corrigir(campo, v, conversa.frase_do_valor(c, campo, v)) is None


# Conversa na demo pública.

def test_inicio_publico_sem_entrada_livre():
    at = abrir()
    assert [b.key for b in at.button if b.key.startswith('caso_')] == ['caso_D03', 'caso_D01', 'caso_D06', 'caso_D09']
    assert not at.file_uploader and not at.text_area and not at.chat_input and not at.text_input
    assert not at.toggle(key='tecnico').value and 'D03' not in tela(at)


def test_decidir_desfazer_e_adiar():
    at = abrir('D03')
    assert '1 decisão para você' in tela(at)
    clicar(at, 'Ainda não sei')
    assert '1 decisão para você' in tela(at)
    clicar(at, 'Decidir o valor')
    clicar(at, 'R$ 1.840,00')
    assert 'Nenhuma dúvida em aberto' in tela(at)
    clicar(at, 'Quanto custa?')
    assert 'R$ 1.840,00 por mês' in tela(at)
    clicar(at, 'Desfazer alterações')
    assert '1 decisão para você' in tela(at)
    assert any(b.label == 'R$ 1.480,00' for b in at.button)


@pytest.mark.parametrize('caso,espera', [
    ('D01', ['Fiação Nove Dunas', 'R$ 38.400,00', 'até o dia 10', 'multa de 2%']),
    ('D03', ['Não encontrei multa']), ('D06', ['não informa preço', 'aviso prévio de vinte dias']),
    ('D09', ['Usina Campo de Bronze', 'R$ 7.200,00', 'renovado automaticamente', '31/07/2026']),
])
def test_perguntas_por_contrato(caso, espera):
    at = abrir(caso)
    for pergunta in ('Quais são os riscos?', 'Quanto custa?', 'Até quando vale?', 'Posso confiar nisso?', 'Ver resumo'):
        clicar(at, pergunta)
    texto = tela(at)
    assert all(e in texto for e in espera) and '106 de 124' in texto and 'reprovado' in texto
    assert len(at.download_button) == 1


def test_corrigir_pela_conversa():
    at = abrir('D01')
    clicar(at, 'Corrigir algo')
    at.selectbox(key='campo').set_value('objeto').run()
    clicar(at, 'Conferir e corrigir')
    assert at.error and 'frase' in at.error[0].value
    frase = next(o for o in at.selectbox(key='frase').options if 'Constitui objeto' in o)
    at.selectbox(key='frase').set_value(frase).run()
    at.text_input(key='valor').set_value('compressores da tecelagem').run()
    clicar(at, 'Conferir e corrigir')
    assert not at.error and 'compressores da tecelagem' in tela(at)
    assert at.session_state['revisao'].ficha['campos']['objeto']['valor'] == 'compressores da tecelagem'


def test_modo_tecnico_revela_e_esconde():
    at = abrir('D03')
    assert not at.tabs
    at.toggle(key='tecnico').set_value(True).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ['Contrato', 'Comparação', 'Etapas', 'Regras', 'JSON']
    assert '18/18' in tela(at) + ''.join(t.value.to_string() for t in at.table)
    assert json.loads(at.json[0].value)['ficha']['estado'] == 'revisar'
    clicar(at, 'R$ 1.480,00')
    assert at.toggle(key='tecnico').value and json.loads(at.json[0].value)['ficha']['estado'] == 'completo'
    at.toggle(key='tecnico').set_value(False).run()
    assert not at.tabs


def test_trocar_contrato_recomeca():
    at = abrir('D03')
    clicar(at, 'R$ 1.840,00')
    clicar(at, 'Trocar contrato')
    at.button(key='caso_D03').click().run()
    assert '1 decisão para você' in tela(at)


# Modo local.

def local(monkeypatch, resposta):
    chamadas = []

    def fake(entrada, tecnica):
        chamadas.append((entrada, tecnica))
        return resposta(entrada) if callable(resposta) else resposta

    monkeypatch.setenv('DEMO_LOCAL', '1')
    monkeypatch.setattr('extrator.pipeline.extrair', fake)
    return AppTest.from_file('app.py', default_timeout=20).run(), chamadas


def gravada(caso):
    x = next(x for x in revisao.campanha()['execucoes']
             if (x['caso'], x['tecnica'], x['repeticao']) == (caso, 'few-shot', 1))
    return Execucao.model_validate(x['execucao'])


@pytest.mark.parametrize('caso', ['D01', 'D09'])
def test_local_uma_extracao_por_clique(monkeypatch, caso):
    entrada = revisao.entrada(caso)
    at, chamadas = local(monkeypatch, gravada(caso))
    assert not chamadas
    if caso == 'D09':
        at.file_uploader(key='pdf').set_value(('contrato.pdf', entrada, 'application/pdf')).run()
    else:
        at.text_area(key='texto').set_value(entrada).run()
    assert not chamadas
    clicar(at, 'Ler contrato')
    assert chamadas == [(entrada, 'few-shot')] and '0,0021' in tela(at)
    clicar(at, 'Quanto custa?')
    at.toggle(key='tecnico').set_value(True).run()
    assert len(chamadas) == 1 and 'Comparação' not in [t.label for t in at.tabs]


def test_local_erros_sem_ficha(monkeypatch):
    evento = dict(etapa='extracao', custo_usd=None, falhas=[{}] * 3)
    erro = Execucao(erro='Falha na API OpenAI: APITimeoutError.', eventos=[evento])
    at, chamadas = local(monkeypatch, erro)
    clicar(at, 'Ler contrato')
    assert not chamadas and at.error
    at.text_area(key='texto').set_value('Contrato qualquer').run()
    clicar(at, 'Ler contrato')
    assert 'três tentativas' in at.error[0].value and 'cobrança' in at.error[0].value
    assert len(chamadas) == 1 and at.text_area(key='texto').value == 'Contrato qualquer'
    at, _ = local(monkeypatch, Execucao(erro='Entrada ilegível ou incompleta.'))
    at.file_uploader(key='pdf').set_value(('x.pdf', b'%PDF quebrado', 'application/pdf')).run()
    clicar(at, 'Ler contrato')
    assert 'Nada foi cobrado' in at.error[0].value


def test_local_sem_chave_nao_chama(monkeypatch):
    at, chamadas = local(monkeypatch, None)
    monkeypatch.delenv('OPENAI_API_KEY')
    at.text_area(key='texto').set_value('Contrato qualquer').run()
    clicar(at, 'Ler contrato')
    assert not chamadas and 'OPENAI_API_KEY' in at.error[0].value


# O candidato medido não muda.

def test_versoes_iguais_nos_dois_locks():
    def versoes(p):
        return {x['name']: x['version'] for x in tomllib.loads(p.read_text())['package']}

    raiz, demo = versoes(AQUI.parent / 'uv.lock'), versoes(AQUI / 'uv.lock')
    assert all(raiz[n] == demo[n] for n in ('openai', 'pydantic', 'pydantic-core', 'pypdf'))
    fontes = revisao.campanha()['config']['fontes_sha256']
    assert all(hashlib.sha256((AQUI.parent / n).read_bytes()).hexdigest() == h for n, h in fontes.items())
