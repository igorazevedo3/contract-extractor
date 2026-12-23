import hashlib
import importlib
import json
import socket
import sys
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType

import pytest
from openai import OpenAI
from streamlit.testing.v1 import AppTest

import chave
import conversa
import revisao
import versao
from extrator import pipeline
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


def leitor(**pedido):
    # O simulador só conhece as páginas depois da primeira execução.
    at = AppTest.from_file('app.py', default_timeout=20).run()
    for nome, valor in pedido.items():
        at.query_params[nome] = valor
    at.switch_page('leitor.py').run()
    assert not at.exception
    return at


def abrir(caso=None):
    at = leitor()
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

def test_inicio_publico_mostra_exemplos_e_recolhe_o_envio():
    at = abrir()
    assert [b.key for b in at.button if (b.key or '').startswith('caso_')] == ['caso_D03', 'caso_D01', 'caso_D06', 'caso_D09']
    assert not at.chat_input and not at.expander[0].proto.expanded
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
    return leitor(), chamadas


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
        at.file_uploader(key='pdf').set_value(('contrato.pdf', entrada, 'application/pdf'))
    else:
        at.text_area(key='texto').set_value(entrada)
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
    at.text_area(key='texto').set_value('Contrato qualquer')
    clicar(at, 'Ler contrato')
    assert 'três tentativas' in at.error[0].value and 'cobrança' in at.error[0].value
    assert len(chamadas) == 1 and at.text_area(key='texto').value == 'Contrato qualquer'
    at, _ = local(monkeypatch, Execucao(erro='Entrada ilegível ou incompleta.'))
    at.file_uploader(key='pdf').set_value(('x.pdf', b'%PDF quebrado', 'application/pdf'))
    clicar(at, 'Ler contrato')
    assert 'Nada foi cobrado' in at.error[0].value


def test_local_sem_chave_nao_chama(monkeypatch):
    at, chamadas = local(monkeypatch, None)
    monkeypatch.delenv('OPENAI_API_KEY')
    at.text_area(key='texto').set_value('Contrato qualquer')
    clicar(at, 'Ler contrato')
    assert not chamadas and 'OPENAI_API_KEY' in at.error[0].value


# A chave de quem visita a demo pública.

DO_VISITANTE = 'sk-proj-visitante-0123456789'
DO_AMBIENTE = 'sk-proj-ambiente-0123456789'
MODULOS = ('chave', 'conversa', 'marca', 'revisao', 'textos_case', 'versao')


@pytest.fixture
def openai_falsa(monkeypatch):
    """O extrator e o cliente da OpenAI de verdade, falando com um servidor desta máquina."""
    monkeypatch.undo()
    recebidos, recusas = [], []

    class Rede(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers['Content-Length']))
            autorizacao = self.headers['Authorization']
            recebidos.append(autorizacao)
            if recusas:
                codigo, tipo = recusas[0]
                return self.responder(codigo, {'error': {'message': f'Falhou: {autorizacao}', 'code': tipo}})
            proposta = gravada('D01').primeira.model_dump_json()
            self.responder(200, {
                'id': 'r', 'object': 'response', 'created_at': 0, 'status': 'completed', 'model': 'm', 'tools': [],
                'parallel_tool_calls': False, 'tool_choice': 'auto',
                'output': [{'id': 'm', 'type': 'message', 'role': 'assistant', 'status': 'completed',
                            'content': [{'type': 'output_text', 'text': proposta, 'annotations': []}]}],
                'usage': {'input_tokens': 1000, 'output_tokens': 100, 'total_tokens': 1100,
                          'input_tokens_details': {'cached_tokens': 0},
                          'output_tokens_details': {'reasoning_tokens': 0}}})

        def responder(self, codigo, corpo):
            dados = json.dumps(corpo).encode()
            self.send_response(codigo)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def log_message(self, *args):
            pass

    servidor = ThreadingHTTPServer(('127.0.0.1', 0), Rede)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    monkeypatch.setenv('OPENAI_BASE_URL', f'http://127.0.0.1:{servidor.server_port}/v1')
    monkeypatch.setenv('OPENAI_API_KEY', DO_AMBIENTE)
    monkeypatch.delenv('DEMO_LOCAL', raising=False)
    yield recebidos, recusas
    servidor.shutdown()
    servidor.server_close()


def ler_com(at, segredo, texto):
    at.text_input(key='chave').set_value(segredo)
    at.text_area(key='texto').set_value(texto)
    return clicar(at, 'Ler contrato')


def test_leitura_publica_usa_so_a_chave_do_visitante(openai_falsa, caplog):
    recebidos, _ = openai_falsa
    at = ler_com(leitor(), f' {DO_VISITANTE} ', revisao.entrada('D01'))
    assert recebidos and set(recebidos) == {f'Bearer {DO_VISITANTE}'}
    assert 'Fiação Nove Dunas' in tela(at) and 'Custo desta leitura' in tela(at)
    at.toggle(key='tecnico').set_value(True).run()
    guardado = str([at.session_state[k] for k in ('contrato', 'revisao', 'msgs')])
    for lugar in (tela(at), at.json[0].value, guardado, caplog.text):
        assert 'visitante-0123' not in lugar
    clicar(at, 'Trocar contrato')
    campo = at.text_input(key='chave')  # Para ler outro sem colar de novo.
    assert campo.value.strip() == DO_VISITANTE and campo.proto.set_value  # Sem isto, o navegador mostra vazio.
    texto = at.text_area(key='texto')
    assert texto.value == '' and texto.proto.set_value


@pytest.mark.parametrize('recusa,espera', [
    ((401, 'invalid_api_key'), 'recusou a chave'), ((403, 'x'), 'não tem permissão'),
    ((429, 'insufficient_quota'), 'sem crédito')])
def test_chave_recusada_explica_sem_mostrar_nem_trocar(openai_falsa, caplog, recusa, espera):
    recebidos, recusas = openai_falsa
    recusas.append(recusa)
    at = ler_com(leitor(), DO_VISITANTE, 'Contrato qualquer')
    assert espera in at.error[0].value and recebidos == [f'Bearer {DO_VISITANTE}']
    assert 'visitante-0123' not in tela(at) + caplog.text


@pytest.mark.parametrize('segredo,espera', [('', 'Falta a sua chave'), ('minha senha', 'não parece ser da OpenAI')])
def test_sem_chave_valida_nada_sai_da_maquina(openai_falsa, segredo, espera):
    at = ler_com(leitor(), segredo, 'Contrato qualquer')
    assert espera in at.error[0].value and not openai_falsa[0]
    with pytest.raises(ValueError):
        chave.extrair('Contrato qualquer', segredo)
    assert not openai_falsa[0]


def test_chave_contrato_e_botao_vao_juntos():
    # Fora de um formulário, a chave digitada antes de um Tab nunca chega ao servidor. O simulador não tem teclado.
    at = leitor(chave='1')
    botao = next(b for b in at.button if b.label == 'Ler contrato')
    campos = at.text_input(key='chave'), at.text_area(key='texto'), at.file_uploader(key='pdf'), botao
    assert {c.proto.form_id for c in campos} == {'envio'}


def test_contrato_longo_demais_nao_gasta_a_chave(openai_falsa):
    at = ler_com(leitor(), DO_VISITANTE, 'a' * (chave.MAXIMO_DE_LETRAS + 1))
    assert '100 mil letras' in at.error[0].value and not openai_falsa[0]


def test_visitantes_ao_mesmo_tempo_nao_trocam_de_chave(openai_falsa):
    recebidos, _ = openai_falsa
    chaves = [f'sk-proj-pessoa-{n}-0123456789' for n in range(6)]
    texto = revisao.entrada('D01')
    esperar = threading.Barrier(len(chaves))
    recusas = []

    def visitar(c):
        esperar.wait()
        chave.extrair(texto, c)
        try:
            chave._pipeline.extrair(texto, 'few-shot')
        except RuntimeError as erro:
            recusas.append(str(erro))

    threads = [threading.Thread(target=visitar, args=(c,)) for c in chaves]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert {r.removeprefix('Bearer ') for r in recebidos} == set(chaves)
    assert len({recebidos.count(f'Bearer {c}') for c in chaves}) == 1
    # Depois da leitura, nenhuma chave sobra na thread, e a do ambiente não entra no lugar.
    assert recusas == ['Leitura sem a chave do visitante.'] * len(chaves)
    assert pipeline.OpenAI is OpenAI  # O pipeline do resto do projeto não foi alterado.


def test_recarga_no_meio_de_uma_leitura_mantem_a_chave(openai_falsa, monkeypatch):
    recebidos, _ = openai_falsa
    antes, ler_agora = chave, chave._pipeline.ler

    def ler_com_recarga(entrada):
        # O pior caso: só o módulo da chave recarrega, entre o começo da leitura e a criação do cliente.
        monkeypatch.delitem(sys.modules, 'chave')
        assert importlib.import_module('chave') is not antes
        return ler_agora(entrada)

    monkeypatch.setattr(chave._pipeline, 'ler', ler_com_recarga)
    assert antes.extrair(revisao.entrada('D01'), DO_VISITANTE).final
    assert set(recebidos) == {f'Bearer {DO_VISITANTE}'}


@pytest.mark.parametrize('primeira_vez', [True, False])
def test_arquivos_trocados_com_a_pagina_no_ar(monkeypatch, primeira_vez):
    """O Streamlit Cloud troca os arquivos sem reiniciar o Python, e os módulos antigos ficam na memória."""
    for nome in [n for n in sys.modules if n.split('.')[0] in ('extrator', *MODULOS)]:
        monkeypatch.setitem(sys.modules, nome, sys.modules[nome])  # Volta ao normal no fim do teste.
    monkeypatch.setitem(sys.modules, 'conversa', ModuleType('conversa'))
    sys.modules['conversa'].__file__ = conversa.__file__
    if primeira_vez:  # A versão no ar antes desta onda não tinha o carimbo.
        monkeypatch.delitem(sys.modules, 'versao')
    else:
        monkeypatch.setattr(versao, '_AO_CARREGAR', {})
    assert 'Dois preços' in ' '.join(b.label for b in leitor().button)
    assert sys.modules['conversa'].CARTOES == conversa.CARTOES


# Links da apresentação.

def test_links_abrem_a_demo_no_ponto_certo():
    at = leitor(exemplo='D06', tecnico='1')
    assert at.session_state['contrato'].caso == 'D06' and at.toggle(key='tecnico').value
    at = leitor(chave='1')
    assert 'contrato' not in at.session_state and at.expander[0].proto.expanded
    assert 'contrato' not in leitor(exemplo='D10').session_state


# O candidato medido não muda.

def test_versoes_iguais_nos_dois_locks():
    def versoes(p):
        return {x['name']: x['version'] for x in tomllib.loads(p.read_text())['package']}

    raiz, demo = versoes(AQUI.parent / 'uv.lock'), versoes(AQUI / 'uv.lock')
    assert all(raiz[n] == demo[n] for n in ('openai', 'pydantic', 'pydantic-core', 'pypdf'))
    fontes = revisao.campanha()['config']['fontes_sha256']
    assert all(hashlib.sha256((AQUI.parent / n).read_bytes()).hexdigest() == h for n, h in fontes.items())
