import json
import time
from pathlib import Path

import httpx
import pytest


DEV = Path(__file__).resolve().parents[1] / 'evals/dev'
D01, D02, D03 = [(DEV / f'D0{i}.txt').read_text('utf-8') for i in range(1, 4)]
PARCELA = {'centavos': 320000, 'trecho': '12 parcelas mensais de R$ 3.200,00'}
TOTAL = {'centavos': 3840000, 'trecho': 'preço total do contrato é de R$ 38.400,00'}
MENSAL = {'centavos': 87550, 'trecho': 'seis mensalidades de R$ 875,50 cada'}


def mensagem(parcela=None, total=None):
    texto = json.dumps({'parcela': parcela, 'total': total})
    return {'type': 'message', 'role': 'assistant', 'status': 'completed', 'id': 'msg_1',
            'content': [{'type': 'output_text', 'text': texto, 'annotations': []}]}


def busca(campo='ambos'):
    return {'type': 'function_call', 'name': 'buscar_evidencias', 'call_id': 'call_1',
            'arguments': json.dumps({'campo': campo})}


@pytest.fixture
def api(monkeypatch):
    # Só o transporte é simulado: o SDK monta a requisição e faz o parse real.
    fila, pedidos = [], []

    def enviar(self, request, **kwargs):
        pedidos.append(json.loads(request.content))
        if not fila:
            pytest.fail('chamada adicional')
        item = fila.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, int):
            return httpx.Response(item, request=request, json={'error': 'segredo'})
        if isinstance(item, tuple):
            return httpx.Response(item[0], request=request, headers={'x-request-id': 'req_1'},
                                  json={'error': {'message': 'segredo', 'code': item[1]}})
        uso = {'input_tokens': 100, 'input_tokens_details': {'cached_tokens': 20},
               'output_tokens': 10, 'total_tokens': 110, 'output_tokens_details': {}}
        return httpx.Response(200, request=request, json={
            'object': 'response', 'id': 'resp_1', 'status': 'completed',
            'output': [item], 'usage': uso,
        })

    monkeypatch.setenv('OPENAI_API_KEY', 'ficticia')
    monkeypatch.setattr(httpx.Client, 'send', enviar)
    monkeypatch.setattr(time, 'sleep', lambda s: None)
    return fila, pedidos


def test_troca_no_mesmo_paragrafo_exige_busca_e_correcao(api):
    from extrator.risco import provar

    fila, pedidos = api
    fila.extend([mensagem(TOTAL, PARCELA), busca(), mensagem(PARCELA, TOTAL)])
    r = provar(D01)
    assert r['primeira']['parcela'] == TOTAL
    assert r['final'] == {'parcela': PARCELA, 'total': TOTAL}
    assert r['pendencias'] == []
    assert len(pedidos) == len(r['eventos']) == 3
    assert pedidos[1]['tools'][0]['name'] == 'buscar_evidencias'
    assert 'parsed_arguments' not in pedidos[2]['input'][-2]
    retorno = pedidos[2]['input'][-1]
    assert retorno['type'] == 'function_call_output' and retorno['call_id'] == 'call_1'
    assert '3.200,00' in retorno['output'] and '38.400,00' in retorno['output']
    assert not pedidos[2].get('tools')
    for e in r['eventos']:
        assert (e['entrada'], e['cache'], e['saida']) == (100, 20, 10)
        assert e['custo_usd'] == pytest.approx(0.0001065)
        assert e['latencia_ms'] >= 0
        assert 'R$' not in str(e) and 'ficticia' not in str(e)


def test_total_calculado_persistente_nao_e_confirmado(api):
    from extrator.risco import provar

    falso = mensagem(MENSAL, {**MENSAL, 'centavos': 525300})
    api[0].extend([falso, busca('total'), falso])
    r = provar(D02)
    assert r['final'] == {'parcela': MENSAL, 'total': None}
    assert r['estado'] == 'revisar'


def test_conflito_persiste_mesmo_se_modelo_mudar_de_lado(api):
    from extrator.risco import provar

    a = {'centavos': 148000, 'trecho': 'Mensalidade integral por todos os enlaces: R$ 1.480,00'}
    b = {'centavos': 184000, 'trecho': 'preço mensal integral por todos os enlaces é de R$ 1.840,00'}
    api[0].extend([mensagem(a), busca('parcela'), mensagem(b)])
    r = provar(D03)
    assert r['estado'] == 'revisar' and r['final']['parcela'] is None
    assert 'conflito' in r['pendencias'][0]['motivo']
    assert all(p['trecho'] in str(r['pendencias']) for p in [a, b])
    assert len(api[1]) == 3


def test_argumento_invalido_interrompe_rodada(api):
    from extrator.risco import provar

    api[0].extend([mensagem(TOTAL, PARCELA), busca('segredo')])
    r = provar(D01)
    assert r['estado'] == 'erro' and 'argumento' in r['erro'].lower()
    assert 'segredo' not in str(r) and len(api[1]) == 2


def test_falha_persistente_esgota_tentativas_sem_vazamento(api):
    from extrator.risco import provar

    api[0].extend([500] * 3)
    r = provar(D01)
    assert r['estado'] == 'erro' and 'HTTP 500' in r['erro'] and r['final'] is None
    assert len(api[1]) == 3 and len(r['eventos']) == 1
    (e,) = r['eventos']
    assert [f['status'] for f in e['falhas']] == [500] * 3
    assert e['custo_usd'] is None and r['custo_usd'] is None
    assert 'segredo' not in str(r) and 'ficticia' not in str(r)


@pytest.mark.parametrize('falha,tipo,status', [
    (httpx.ConnectError('segredo'), 'APIConnectionError', None),
    (httpx.ReadTimeout('segredo'), 'APITimeoutError', None),
    ((408, None), 'APIStatusError', 408),
    ((429, 'rate_limit_exceeded'), 'RateLimitError', 429),
    ((503, None), 'InternalServerError', 503),
])
def test_falha_transitoria_tenta_de_novo_e_registra(api, monkeypatch, falha, tipo, status):
    from extrator.risco import provar

    esperas = []
    monkeypatch.setattr(time, 'sleep', esperas.append)
    api[0].extend([falha, falha, mensagem(PARCELA, TOTAL)])
    r = provar(D01)
    assert r['estado'] == 'completo' and len(api[1]) == 3
    assert api[1][0] == api[1][1] == api[1][2]
    (e,) = r['eventos']
    assert [f['tipo'] for f in e['falhas']] == [tipo] * 2
    assert all(f['status'] == status and f['latencia_ms'] >= 0 for f in e['falhas'])
    assert e['custo_usd'] == pytest.approx(0.0001065)
    assert len(esperas) == 2 and 0 < esperas[0] < esperas[1]
    assert 'segredo' not in str(r)


@pytest.mark.parametrize('falha', [(400, 'invalid'), (401, 'invalid_api_key'), (403, None),
                                   (429, 'insufficient_quota')])
def test_falha_definitiva_nao_repete(api, falha):
    from extrator.risco import provar

    api[0].append(falha)
    r = provar(D01)
    assert r['estado'] == 'erro' and len(api[1]) == 1
    (f,) = r['eventos'][0]['falhas']
    assert (f['status'], f['codigo'], f['requisicao']) == (*falha, 'req_1')
    assert 'segredo' not in str(r)


def test_codigo_inesperado_do_provedor_nao_e_gravado(api):
    from extrator.risco import provar

    api[0].append((400, 'segredo com espaços'))
    assert 'segredo' not in str(provar(D01))


@pytest.mark.parametrize('espontanea', [False, True])
def test_cli_preserva_naturais_e_so_injeta_se_necessario(api, capsys, espontanea):
    from extrator.risco import main

    fila, pedidos = api
    correcao = [busca(), mensagem(PARCELA, TOTAL)]
    if espontanea:
        fila.extend([mensagem(TOTAL, PARCELA), *correcao])
    else:
        fila.append(mensagem(PARCELA, TOTAL))
    fila.extend([mensagem(MENSAL), mensagem()])
    if not espontanea:
        fila.extend(correcao)
    assert main() == 0
    resultados = [json.loads(linha) for linha in capsys.readouterr().out.splitlines()]
    a, b, c, *extra = resultados
    assert [r['caso'] for r in (a, b, c)] == ['D01', 'D02', 'D03']
    assert all(r['origem'] == 'natural' for r in (a, b, c))
    assert a['final'] == {'parcela': PARCELA, 'total': TOTAL}
    assert b['final'] == {'parcela': MENSAL, 'total': None} and not b['pendencias']
    assert c['estado'] == 'revisar' and c['final'] == {'parcela': None, 'total': None}
    assert len(pedidos) == 5
    if espontanea:
        assert not extra
    else:
        (teste,) = extra
        assert teste['origem'] == 'injetado' and teste['primeira']['parcela'] == TOTAL
        assert a['primeira']['parcela'] == PARCELA and teste['final'] == a['final']
        assert [e['etapa'] for e in teste['eventos']] == ['busca', 'correcao']
        assert teste['custo_usd'] == pytest.approx(0.000213)


@pytest.mark.parametrize('falha', ['D01', 'D02', 'injetado'])
def test_cli_reprova_correcao_persistente(api, capsys, falha):
    from extrator.risco import main

    fila, _ = api
    troca = mensagem(TOTAL, PARCELA)
    if falha == 'D01':
        fila.extend([troca, busca(), troca])
    else:
        fila.append(mensagem(PARCELA, TOTAL))
    if falha == 'D02':
        fila.extend([mensagem(), busca('parcela'), mensagem()])
    else:
        fila.append(mensagem(MENSAL))
    fila.append(mensagem())
    if falha == 'injetado':
        fila.extend([busca(), troca])
    codigo = main()
    resultados = [json.loads(linha) for linha in capsys.readouterr().out.splitlines()]
    assert [r['caso'] for r in resultados[:3]] == ['D01', 'D02', 'D03']
    assert resultados[{'D01': 0, 'D02': 1, 'injetado': 3}[falha]]['estado'] == 'revisar'
    assert codigo == 1


@pytest.mark.parametrize('estado', ['completo', 'revisar'])
def test_cli_reprova_d03_sem_conflito(api, monkeypatch, estado):
    from extrator import risco

    api[0].extend([mensagem(TOTAL, PARCELA), busca(), mensagem(PARCELA, TOTAL), mensagem(MENSAL)])
    provar = risco.provar

    def sem_conflito(texto):
        if texto != D03:
            return provar(texto)
        pendencias = [] if estado == 'completo' else [{'alvo': 'parcela', 'motivo': 'ausente'}]
        return {'estado': estado, 'pendencias': pendencias, 'eventos': [{}]}

    monkeypatch.setattr(risco, 'provar', sem_conflito)
    assert risco.main() == 1


def test_cli_para_em_erro(api, capsys):
    from extrator.risco import main

    api[0].extend([500] * 3)
    assert main() == 1
    assert json.loads(capsys.readouterr().out)['estado'] == 'erro'


def test_trecho_inventado_nao_confirma_preco_correto(api):
    from extrator.risco import provar

    falso = mensagem({'centavos': 87550, 'trecho': 'Preço mensal R$ 875,50'})
    api[0].extend([falso, busca('parcela'), falso])
    r = provar(D02)
    assert r['estado'] == 'revisar' and r['final']['parcela'] is None


def test_busca_nao_pode_ignorar_campo_divergente(api):
    from extrator.risco import provar

    api[0].extend([mensagem(), busca('total')])
    r = provar(D02)
    assert r['estado'] == 'erro' and len(api[1]) == 2
