import json
from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter

from test_risco import DEV, api, mensagem


PARCELA = 'valor_parcela_centavos'
TOTAL = 'valor_total_centavos'
TIPOS = ('multa', 'renovacao_automatica', 'rescisao_com_aviso')


@pytest.fixture(autouse=True)
def raiz_no_path(monkeypatch):
    # O entrypoint pytest, ao contrário de python -m pytest, não inclui a raiz.
    monkeypatch.syspath_prepend(DEV.parents[1])


def texto(caso):
    return (DEV / f'{caso}.txt').read_text('utf-8')


def proposta(caso):
    g = json.loads((DEV / f'{caso}.json').read_text('utf-8'))
    dados = {k: {'valor': v, 'trechos': g['evidencias'].get(k, [])}
             for k, v in g['campos'].items()}
    return {**dados, **{k: g['alertas'].get(k, []) for k in TIPOS}}


def resposta(dados):
    item = mensagem()
    item['content'][0]['text'] = json.dumps(dados)
    return item


def busca(*alvos):
    return {'type': 'function_call', 'name': 'buscar_evidencias', 'call_id': 'c1',
            'arguments': json.dumps({'alvos': alvos})}


def executar(entrada):
    from extrator.pipeline import extrair

    return extrair(entrada, 'zero-shot').model_dump()


def test_ilegivel_antes_da_api(api):
    pdf = PdfWriter()
    pdf.add_page(PdfReader(DEV / 'D09.pdf').pages[0])
    pdf.add_blank_page(200, 200)
    buf = BytesIO()
    pdf.write(buf)
    for entrada in [' \n ', b'', b'%PDF-1.4 quebrado', buf.getvalue()]:
        r = executar(entrada)
        assert r['erro'] and r['final'] is None and not r['eventos']
    assert not api[1]


def test_pdf_localiza_uma_vez_por_pagina_no_bloco_inicial():
    from extrator.documento import ler, localizar

    pdf = PdfWriter()
    pagina = PdfReader(DEV / 'D09.pdf').pages[0]
    pdf.add_page(pagina)
    pdf.add_page(pagina)
    buf = BytesIO()
    pdf.write(buf)
    documento = ler(buf.getvalue())
    trecho = 'aparas de papel. A contratada fornecerá comprovante de pesagem a cada viagem. A contratante'
    locais = list(localizar(documento, trecho))
    assert [(e.pagina, e.paragrafo) for e, _, _ in locais] == [(1, 4), (2, 4)]
    for e, bloco, inicio in locais:
        assert e.trecho == trecho.replace('. A', '.\nA')
        assert bloco.trecho[inicio:inicio + len(e.trecho)] == e.trecho
    assert not list(localizar(documento, 'de antecedência. PACTO DE COLETA'))


@pytest.mark.parametrize('caso', [f'D{i:02}' for i in range(1, 13)])
def test_validacao_dos_casos_dev(api, caso):
    dados = proposta(caso)
    api[0].append(resposta(dados))
    r = executar(texto(caso))
    f = r['final']
    assert not r['erro'] and len(f['campos']) == 11
    assert f['estado'] == ('completo' if caso in ('D01','D02','D04','D05','D07','D09') else 'revisar')
    for k, campo in f['campos'].items():
        valor = dados[k]['valor']
        assert campo['valor'] == valor
        if valor is not None:
            assert campo['situacao'] == 'confirmado' and campo['evidencias']
        elif caso == 'D02' and k == TOTAL:
            assert campo['situacao'] == 'ausente'
    assert sorted(a['tipo'] for a in f['alertas']) == sorted(k for k in TIPOS if dados[k])
    for item in [*f['campos'].values(), *f['alertas'], *f['pendencias']]:
        for e in item['evidencias']:
            assert e['pagina'] is None and e['paragrafo'] >= 1
            assert e['trecho'] in texto(caso).split('\n\n')[e['paragrafo'] - 1]
    if caso in ('D10', 'D11', 'D12'):
        assert f['alertas'][0]['evidencias'][0]['trecho'] in dados[f['alertas'][0]['tipo']]
        assert {'contratante', 'contratada', 'inicio'} <= {p['alvo'] for p in f['pendencias']}


@pytest.mark.parametrize('arg', ['D01', 'D03', 'D09', str(DEV/'D09.txt'), str(DEV/'D09.pdf')])
def test_cli_json_e_localizacao(api, capsys, arg):
    from extrator.pipeline import main

    caso = arg if len(arg) == 3 else 'D09'
    api[0].append(resposta(proposta(caso)))
    assert main([arg]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r['final']['documento_id'] == caso
    if caso == 'D09':
        e = r['final']['campos'][TOTAL]['evidencias'][0]
        assert (e['pagina'], e['paragrafo']) == ((None, 5) if arg.endswith('.txt') else (1, 9))


def test_conflito_preserva_partes_e_primeira(api):
    a, b = proposta('D03'), proposta('D03')
    a[PARCELA]['valor'], b[PARCELA]['valor'] = 148000, 184000
    b['contratante']['valor'] = 'outra'
    api[0].extend([resposta(a), busca(PARCELA), resposta(b)])
    r = executar(texto('D03'))
    assert r['primeira'] == a and r['final']['estado'] == 'revisar'
    assert r['final']['campos']['contratante']['valor'] == 'Cerâmica Lago de Giz Ltda.'
    p, = r['final']['pendencias']
    assert p['alvo'] == PARCELA and 'conflito' in p['motivo']
    retorno = api[1][2]['input'][-1]
    assert retorno['call_id'] == 'c1' and retorno['type'] == 'function_call_output'
    for preco in ('1.480,00', '1.840,00'):
        assert preco in str(p['evidencias']) and preco in retorno['output']
    assert len(r['eventos']) == 3 and r['custo_usd'] == pytest.approx(0.0003195)
    for e in r['eventos']:
        assert e['latencia_ms'] >= 0 and e['custo_usd'] == pytest.approx(0.0001065)
        assert not any(s in str(e) for s in ('R$', 'Cerâmica', 'ficticia', 'Extraia'))


@pytest.mark.parametrize('antes,depois,alvos', [
    ('0001-17', '0001-18', ['cnpj_contratante']),
    ('01/04/2026', '01/04/2028', ['inicio', 'fim']),
    ('12 parcelas', '11 parcelas', [PARCELA, TOTAL]),
])
def test_divergencia_isolada(api, antes, depois, alvos):
    dados = json.loads(json.dumps(proposta('D01')).replace(antes, depois))
    if 'inicio' in alvos:
        dados['inicio']['valor'] = '2028-04-01'
    if 'cnpj_contratante' in alvos:
        dados['cnpj_contratante']['valor'] = '99783001000118'
    api[0].extend([resposta(dados), busca(*alvos), resposta(dados)])
    f = executar(texto('D01').replace(antes, depois))['final']
    assert {p['alvo'] for p in f['pendencias']} == set(alvos)
    for k, c in f['campos'].items():
        if k in alvos:
            assert c['situacao'] == 'pendente' and c['valor'] is None and c['evidencias']
        else:
            assert c['situacao'] == 'confirmado'


def test_correcao_e_espacos(api):
    a = proposta('D01')
    a['objeto']['valor'] = 'fantasia'
    a['periodicidade']['valor'] = 'semanal'
    api[0].extend([resposta(a), busca('objeto', 'periodicidade'), resposta(proposta('D01'))])
    r = executar(texto('D01').replace('dos compressores', 'dos\n  compressores'))
    assert r['primeira'] == a and r['final']['estado'] == 'completo'
    assert 'dos\n  compressores' in r['final']['campos']['objeto']['evidencias'][0]['trecho']


def test_negacao_repeticao_e_citacao_inexistente(api):
    a = proposta('D02')
    a['multa'] = ['multa por rescisão.', 'Multa de 10%']
    a['renovacao_automatica'] *= 2
    api[0].extend([resposta(a), busca('multa'), resposta(a)])
    f = executar(texto('D02'))['final']
    assert sorted(x['tipo'] for x in f['alertas']) == sorted(TIPOS[1:])
    assert f['estado'] == 'revisar' and f['pendencias'][0]['alvo'] == 'multa'


def test_negacao_sem_citacao_inventada(api):
    a = proposta('D08')
    a['multa'] = ['multa.']
    a['renovacao_automatica'] = ['renovação automática.']
    a['rescisao_com_aviso'] = ['rescindir o ajuste sem aviso prévio']
    api[0].extend([resposta(a), busca(*TIPOS), resposta(a)])
    assert executar(texto('D08'))['final']['alertas'] == []


def test_rotulo_contrario_e_cnpj_da_outra_parte(api):
    a = proposta('D01')
    a['contratante'] = a['contratada']
    a['cnpj_contratante'] = a['cnpj_contratada']
    api[0].extend([resposta(a), busca('contratante', 'cnpj_contratante'), resposta(a)])
    f = executar(texto('D01'))['final']
    assert {p['alvo'] for p in f['pendencias']} == {'contratante', 'cnpj_contratante'}
    assert f['campos']['cnpj_contratada']['situacao'] == 'confirmado'


def test_preco_sem_suporte_e_tipo_errado_nao_perdem_demais_campos(api):
    a = proposta('D02')
    a[TOTAL] = {'valor': 525300, 'trechos': a[PARCELA]['trechos']}
    a['inicio']['valor'] = 20260515
    api[0].extend([resposta(a), busca(TOTAL, 'inicio'), resposta(a)])
    f = executar(texto('D02'))['final']
    assert f['campos'][TOTAL]['valor'] is None and f['campos']['inicio']['valor'] is None
    assert f['campos'][PARCELA]['valor'] == 87550
    assert {p['alvo'] for p in f['pendencias']} == {TOTAL, 'inicio'}


def test_cli_erro_json_sem_chamada(api, capsys):
    from extrator.pipeline import main

    assert main(['inexistente.txt']) == 1
    assert json.loads(capsys.readouterr().out)['erro'] and not api[1]


@pytest.mark.parametrize('chave,rotulo,citacao', [
    ('inicio', 'Fim', 'Fim: 01/04/2026'),
    ('inicio', 'Término da vigência', '01/04/2026'),
    ('fim', 'Início', '01/04/2026'),
    ('inicio', 'Assinatura', 'Assinatura: 01/04/2026'),
    ('fim', 'Data de assinatura', '01/04/2026'),
])
def test_data_com_papel_invertido(api, chave, rotulo, citacao):
    a = proposta('D10')
    a[chave] = {'valor': '2026-04-01', 'trechos': [citacao]}
    api[0].extend([resposta(a), busca(chave), resposta(a)])
    f = executar(texto('D10') + f'\n\n{rotulo}: 01/04/2026')['final']
    assert f['campos'][chave]['situacao'] == 'pendente'
    assert f['campos'][chave]['valor'] is None


@pytest.mark.parametrize('quantidade,total', [('12 (doze)', '900,00'), ('9 (nove)', '900,00')])
def test_quantidade_com_extenso_entre_parenteses(api, quantidade, total):
    parcela = f'{quantidade} parcelas mensais de R$ 100,00'
    preco = f'total de R$ {total}'
    a = proposta('D10')
    a[PARCELA] = {'valor': 10000, 'trechos': [parcela]}
    a[TOTAL] = {'valor': 90000, 'trechos': [preco]}
    api[0].extend([resposta(a), busca(PARCELA, TOTAL), resposta(a)])
    f = executar(texto('D10') + f'\n\n{parcela}, {preco}')['final']
    esperado = 'pendente' if quantidade.startswith('12') else 'confirmado'
    assert {f['campos'][k]['situacao'] for k in (PARCELA, TOTAL)} == {esperado}


@pytest.mark.parametrize('quantidade,total,esperado', [
    ('Treze', 90000, 'pendente'), ('Quatorze', 90000, 'pendente'),
    ('Vinte e quatro', 240000, 'confirmado'), ('Vinte e quatro', 40000, 'pendente'),
    ('Trinta e seis', 360000, 'confirmado'), ('Sessenta', 90000, 'pendente'),
    ('Cento e vinte', 200000, 'pendente'),
    ('Mil e vinte', 200000, 'pendente'),
])
def test_quantidade_por_extenso(api, quantidade, total, esperado):
    parcela = f'{quantidade} parcelas de R$ 100,00'
    preco = f'total de R$ {total // 100},00'
    a = proposta('D10')
    a[PARCELA] = {'valor': 10000, 'trechos': [parcela]}
    a[TOTAL] = {'valor': total, 'trechos': [preco]}
    api[0].extend([resposta(a), busca(PARCELA, TOTAL), resposta(a)])
    f = executar(texto('D10') + f'\n\n{parcela}, {preco}')['final']
    assert {f['campos'][k]['situacao'] for k in (PARCELA, TOTAL)} == {esperado}


@pytest.mark.parametrize('frase,alvos', [
    ('A rescisão poderá ocorrer sem multa nem aviso prévio.', ['multa', 'rescisao_com_aviso']),
    ('A rescisão dispensa aviso prévio e multa.', ['multa', 'rescisao_com_aviso']),
    ('A multa é indevida.', ['multa']),
    ('Multa indevida.', ['multa']),
])
def test_negacao_coordenada_ou_indevida(api, frase, alvos):
    a = proposta('D08')
    for alvo in alvos:
        a[alvo] = [frase]
    api[0].extend([resposta(a), busca(*alvos), resposta(a)])
    r = executar(texto('D08') + '\n\n' + frase)
    assert r['erro'] is None and r['final']['alertas'] == []


def test_multa_por_cobranca_indevida(api):
    frase = 'Multa de 10% por cobrança indevida.'
    a = proposta('D08')
    a['multa'] = [frase]
    api[0].append(resposta(a))
    f = executar(texto('D08') + '\n\n' + frase)['final']
    alerta, = f['alertas']
    assert alerta['tipo'] == 'multa' and alerta['evidencias'][0]['trecho'] == frase


@pytest.mark.parametrize('citacao', ['Multa não incidirá.', 'Multa', 'Multa não'])
def test_negacao_posterior_no_bloco(api, citacao):
    a = proposta('D10')
    a['multa'] = [citacao]
    api[0].extend([resposta(a), busca('multa'), resposta(a)])
    f = executar(texto('D10') + '\n\nMulta não incidirá.')['final']
    assert [x['tipo'] for x in f['alertas']] == ['renovacao_automatica']


@pytest.mark.parametrize('frase,negada,recorte', [
    ('A rescisão exige aviso prévio, mas a multa não incidirá.', 'multa', 'multa'),
    ('Não haverá multa, mas a rescisão exige aviso prévio.', 'multa', 'multa'),
    ('A multa incidirá, mas a rescisão não exige aviso prévio.', 'rescisao_com_aviso', None),
])
def test_negacao_isolada_por_categoria(api, frase, negada, recorte):
    a = proposta('D08')
    a['multa'] = [recorte or frase]
    a['rescisao_com_aviso'] = [frase]
    api[0].extend([resposta(a), busca(negada), resposta(a)])
    f = executar(texto('D08') + '\n\n' + frase)['final']
    assert [x['tipo'] for x in f['alertas']] == list({'multa', 'rescisao_com_aviso'} - {negada})
    assert negada in {p['alvo'] for p in f['pendencias']}


@pytest.mark.parametrize('citacao', ['R$ 900,00', '900,00', 'semanais de R$ 900,00'])
def test_amplia_preco_com_numero_literal_e_papel_no_bloco(api, citacao):
    a = proposta('D09')
    a[PARCELA]['trechos'] = [citacao]
    api[0].extend([resposta(a), busca(PARCELA), resposta(a)])
    r = executar((DEV / 'D09.pdf').read_bytes())
    campo = r['final']['campos'][PARCELA]
    assert campo['valor'] == 90000 and len(r['eventos']) == 1
    assert campo['evidencias'] == [{'pagina': 1, 'paragrafo': 9, 'trecho':
        'Preço total inicial: R$ 7.200,00 em oito parcelas semanais de R$ 900,00.'}]


@pytest.mark.parametrize('valor,citacao,extra', [
    (None, 'R$ 900,00', ''), (90000, 'R$ 7.200,00', ''), (90000, 'parcelas semanais', ''),
    (90000, 'Preço inventado R$ 900,00', ''), (90000, 'R$ 900,00', 'Parcela de R$ 950,00.'),
    (90000, 'Taxa de R$ 900,00', 'Taxa de R$ 900,00.'),
    (90000, 'R$ 900,00', 'Taxa de R$ 900,00.'),
])
def test_nao_amplia_preco_sem_apoio_univoco(api, valor, citacao, extra):
    a = proposta('D09')
    a[PARCELA] = {'valor': valor, 'trechos': [citacao]}
    api[0].extend([resposta(a), busca(PARCELA), resposta(a)])
    f = executar(texto('D09') + '\n\n' + extra)['final']
    assert f['campos'][PARCELA]['situacao'] == 'pendente'
    assert f['campos'][TOTAL]['valor'] == 720000


@pytest.mark.parametrize('trecho', ['seis mensalidades', 'seis mensalidades de R$ 875,50 cada'])
def test_total_nulo_com_trecho_de_parcela_e_ausente(api, trecho):
    a = proposta('D02')
    a[TOTAL]['trechos'] = [trecho]
    api[0].extend([resposta(a), busca(TOTAL), resposta(a)])
    r = executar(texto('D02'))
    assert r['final']['campos'][TOTAL] == {'valor': None, 'situacao': 'ausente', 'evidencias': []}
    assert r['final']['estado'] == 'completo' and len(r['eventos']) == 1
    assert r['primeira'] == a


def test_total_nulo_com_citacao_inventada_persistente(api):
    a = proposta('D02')
    a[TOTAL]['trechos'] = ['Total de R$ 5.253,00']
    api[0].extend([resposta(a), busca(TOTAL), resposta(a)])
    f = executar(texto('D02'))['final']
    assert f['campos'][TOTAL]['situacao'] == 'pendente' and f['estado'] == 'revisar'


@pytest.mark.parametrize('valor', ['semanal', 'outra'])
def test_periodicidade_semanal_com_apoio_plural(api, valor):
    a = proposta('D09')
    a['periodicidade'] = {'valor': valor, 'trechos': ['parcelas semanais']}
    api[0].extend([resposta(a), busca('periodicidade'), resposta(a)])
    r = executar((DEV / 'D09.pdf').read_bytes())
    assert r['final']['campos']['periodicidade']['valor'] == 'outra'
    assert r['primeira'] == a and len(r['eventos']) == 1


@pytest.mark.parametrize('falha', ['api', 'argumento', 'recusa', 'schema'])
def test_erros_explicitos(api, falha):
    item = mensagem()
    if falha == 'recusa':
        item['content'] = [{'type': 'refusal', 'refusal': 'segredo'}]
    if falha == 'argumento':
        a = proposta('D01')
        a[TOTAL]['valor'] = 1
        api[0].append(resposta(a))
        item = busca('segredo')
    api[0].extend([500] * 3 if falha == 'api' else [item])
    r = executar(texto('D01'))
    assert r['erro'] and r['final'] is None and 'segredo' not in str(r)
    assert bool(r['primeira']) == (falha == 'argumento')
