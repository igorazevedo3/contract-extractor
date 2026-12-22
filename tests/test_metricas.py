import json
import shutil
from hashlib import sha256

import pytest

from test_extracao import PARCELA, TOTAL, busca, proposta, raiz_no_path, resposta, texto
from test_risco import DEV, api


def test_variantes_e_correcao_fixa(api, monkeypatch):
    from extrator import pipeline

    dados = proposta('D03')
    dados[PARCELA]['valor'] = 148000
    for tecnica in ('zero-shot', 'few-shot', 'cot'):
        monkeypatch.setattr(pipeline, 'monotonic', iter([1, 3, 6]).__next__, raising=False)
        api[0].extend([resposta(dados), busca(PARCELA), resposta(dados)])
        r = pipeline.extrair(texto('D03'), tecnica)
        assert r.primeira and r.final and (r.primeira_ms, r.final_ms) == (2000, 5000)
    a, b, c = api[1][::3]
    zero, few, cot = [p.pop('instructions') for p in (a, b, c)]
    assert a == b == c and few.startswith(zero) and cot.startswith(zero)
    for nome in ('Tinta de Meteoros', 'Pomar de Ônix'):
        assert nome in few and nome not in zero + cot
    assert 'etapas' in cot and '112525' in few
    assert api[1][1:3] == api[1][4:6] == api[1][7:9]


def avaliar(caso, dados):
    from evals.metricas import pontuar
    from extrator.documento import ler

    g = json.loads((DEV / f'{caso}.json').read_bytes())
    return pontuar(g, ler(texto(caso)), dados, final=False)


def test_snapshot_few_shot_apos_preparo(api, tmp_path, monkeypatch):
    from evals import rodar
    from extrator import prompts

    copia = shutil.copytree(DEV.parent / 'exemplos', tmp_path / 'exemplos')
    monkeypatch.setattr(prompts, 'EXEMPLOS', copia)
    destino = tmp_path / 'resultados/dev.json'
    monkeypatch.setattr(rodar, 'DESTINO', destino)
    salvar = rodar.salvar

    def trocar_exemplo(a, fd):
        salvar(a, fd)
        if a['em_curso']:
            (copia / 'E01.txt').write_text('exemplo alterado')
        else:
            raise KeyboardInterrupt

    monkeypatch.setattr(rodar, 'salvar', trocar_exemplo)
    monkeypatch.setattr(rodar, 'matriz', lambda: [dict(caso='D03', repeticao=1, tecnica='few-shot')])
    dados = proposta('D03')
    dados[PARCELA]['valor'] = 148000
    api[0].extend([resposta(dados), busca(PARCELA), resposta(dados)])
    with pytest.raises(KeyboardInterrupt):
        rodar.main(['dev'])
    hashes = json.loads(destino.read_bytes())['config']['prompts_sha256']
    assert [sha256(p['instructions'].encode()).hexdigest() for p in api[1]] == [
        hashes['few-shot'], hashes['correcao'], hashes['correcao']]


@pytest.mark.parametrize('campo', ['inicio', 'fim'])
def test_data_com_espacos_e_erro_critico(campo):
    d = proposta('D01')
    d[campo]['valor'] = f" {d[campo]['valor']} "
    c = avaliar('D01', d)['campos'][campo]
    assert c['erro_valor'] and c['critico'] and not c['acerto']
    assert not c['rotulo_pontuacao'] and not c['erro_evidencia']


@pytest.mark.parametrize('campo,rotulo,forma', [
    ('contratante', 'CNPJ', False), ('contratada', 'Vigência', False),
    ('pagamento', 'Valor total', False), ('objeto', 'Parcela', False),
    ('cnpj_contratante', 'CNPJ', True), ('contratada', 'Contratada', True),
])
def test_rotulo_deve_corresponder_ao_campo(campo, rotulo, forma):
    d = proposta('D01')
    d[campo]['valor'] = rotulo + ': ' + d[campo]['valor']
    c = avaliar('D01', d)['campos'][campo]
    assert c['erro_valor'] and not c['acerto'] and c['rotulo_pontuacao'] is forma


def test_valor_e_evidencia_independentes():
    d = proposta('D01')
    d[PARCELA]['valor'] = 3840000
    d[TOTAL]['trechos'] = ['R$ 38.400,00']
    d['pagamento']['valor'] = 'Pagamento ' + d['pagamento']['valor'] + '.'
    d['pagamento']['trechos'] = [d['pagamento']['valor']]
    d['contratada']['valor'] = '  TERMOLUME   oficinas ltda.'
    d['objeto']['trechos'][0] += ' inventado'
    d['multa'] = ['multa de 2%']
    p = avaliar('D01', d)
    c = p['campos']
    assert c[PARCELA]['critico'] and not c[PARCELA]['erro_evidencia']
    assert c[TOTAL]['erro_evidencia'] and not c[TOTAL]['critico']
    assert c['pagamento']['rotulo_pontuacao'] and not c['pagamento']['acerto']
    assert not c['pagamento']['erro_evidencia'] and c['contratada']['acerto']
    assert not c['objeto']['acerto'] and not p['localizavel']
    a = p['alertas']['multa']
    assert a['previsto'] and a['esperado'] and not a['acerto']


def test_conflito_ausencia_omissao_e_taxas():
    from evals.metricas import taxas

    assert taxas(9, 10, 12)['precisao'] == .9
    assert taxas(9, 10, 12)['cobertura'] == .75
    assert taxas(0, 0, 0)['cobertura'] is None
    d = proposta('D03')
    assert not avaliar('D03', d)['campos'][TOTAL]['acerto']
    d[PARCELA]['valor'] = 148000
    d[TOTAL]['valor'] = 888000
    d['fim']['valor'] = None
    c = avaliar('D03', d)['campos']
    assert c[TOTAL]['critico'] and c[PARCELA]['critico'] and c[PARCELA]['conflito']
    assert c['fim']['omissao'] and not c['fim']['previsto']


def test_telemetria_com_busca_e_regressao(api):
    from evals.metricas import medir, agregar
    from extrator.pipeline import extrair
    from extrator.documento import ler

    d = proposta('D03')
    d[PARCELA]['valor'] = 148000
    api[0].extend([resposta(d), busca(PARCELA), resposta(d)])
    r = extrair(texto('D03'), 'cot').model_dump()
    r['primeira']['inicio']['valor'] = '2026-06-30'
    r['final']['campos']['fim']['evidencias'][0]['paragrafo'] = 999
    g = json.loads((DEV / 'D03.json').read_bytes())
    m = medir(g, ler(texto('D03')), r)
    s = agregar([m])
    assert s['primeira']['custo_usd'] == .0001065
    assert s['final']['custo_usd'] == .0003195 and s['final']['cache'] == 60
    assert s['final']['localizaveis'] == 0 and s['revisar'] == 1
    assert s['mudancas']['inicio']['recuperados'] == s['mudancas']['fim']['regressoes'] == 1


@pytest.fixture
def campanha(tmp_path, monkeypatch):
    from evals import rodar
    from extrator.documento import ler
    from extrator.schema import Execucao, Proposta
    from extrator.validacao import validar

    destino = tmp_path / 'resultados/dev.json'
    monkeypatch.setattr(rodar, 'DESTINO', destino)
    entradas = {(DEV / 'D09.pdf').read_bytes() if i == 9 else texto(f'D{i:02}'): f'D{i:02}'
                for i in range(1, 13)}
    chamadas = []

    def fake(entrada, tecnica, prompts):
        caso = entradas[entrada]
        chamadas.append((caso, tecnica))
        p = Proposta.model_validate(proposta(caso))
        f, _ = validar(ler(entrada), p, caso)
        e = dict(etapa='extracao', modelo=rodar.MODELO, entrada=100, cache=20, saida=10,
                 custo_usd=.0001065, latencia_ms=1)
        return Execucao(primeira=p, final=f, eventos=[e], primeira_ms=2, final_ms=3,
                        custo_usd=e['custo_usd'])

    monkeypatch.setattr(rodar, 'extrair_preparado', fake)
    return rodar, destino, chamadas


def test_matriz_pdf_desempate_e_resumo_offline(campanha, capsys):
    rodar, destino, chamadas = campanha
    assert rodar.main(['H']) != 0 and not destino.exists()
    assert rodar.main(['dev']) == 0
    a = json.loads(destino.read_bytes())
    assert len(chamadas) == 72 and len(set(chamadas)) == 36
    assert all(chamadas.count(c) == 2 for c in chamadas)
    assert a['resumo']['candidato'] == 'zero-shot'
    assert a['resumo']['tecnicas']['cot']['excertos']['execucoes'] == 6
    assert a['resumo']['gasto_usd'] == .007668
    assert rodar.main(['dev']) == 0
    capsys.readouterr()
    assert rodar.main(['resumo']) == 0
    assert json.loads(capsys.readouterr().out) == a['resumo'] and len(chamadas) == 72


@pytest.mark.parametrize('incompleta', [False, True])
def test_pausa_persistente(campanha, monkeypatch, incompleta):
    rodar, destino, chamadas = campanha
    fake = rodar.extrair_preparado

    def cara(*args):
        r = fake(*args)
        if incompleta:
            r.eventos[0]['cache'] = None
        else:
            r.eventos[0].update(entrada=800000, cache=0, saida=0, custo_usd=.6)
            r.custo_usd = .6
        return r

    monkeypatch.setattr(rodar, 'extrair_preparado', cara)
    for _ in range(2):
        assert rodar.main(['dev']) != 0
    a = json.loads(destino.read_bytes())
    assert len(chamadas) == (1 if incompleta else 2)
    assert a['resumo']['gasto_usd'] == (None if incompleta else 1.2)
    assert a['resumo']['candidato'] is None


@pytest.mark.parametrize('arquivo', ['manifesto.json', 'dev/D09.txt', 'exemplos/E02.json'])
def test_integridade_antes_de_gastar(campanha, tmp_path, monkeypatch, arquivo):
    rodar, _, chamadas = campanha
    for pasta in ['dev', 'exemplos']:
        shutil.copytree(DEV.parent / pasta, tmp_path / pasta)
    shutil.copy(DEV.parent / 'manifesto.json', tmp_path)
    monkeypatch.setattr(rodar, 'RAIZ', tmp_path)
    with (tmp_path / arquivo).open('ab') as f:
        f.write(b' ')
    assert rodar.main(['dev']) != 0 and not chamadas


def test_interrupcao_ambigua_bloqueia_reenvio(campanha, monkeypatch):
    rodar, destino, chamadas = campanha
    with monkeypatch.context() as m:
        def interromper(*args):
            raise KeyboardInterrupt
        m.setattr(rodar, 'extrair_preparado', interromper)
        with pytest.raises(KeyboardInterrupt):
            rodar.main(['dev'])
    assert destino.exists() and rodar.main(['dev']) != 0 and not chamadas


def test_selecao_por_repeticao_custo_latencia_e_falha(campanha):
    from evals.metricas import resumir

    rodar, _, _ = campanha
    _, casos, prompts = rodar.preparar()
    linhas = []
    for chave in rodar.matriz():
        t = chave['tecnica']
        r = rodar.extrair_preparado(casos[chave['caso']][0], t, prompts)
        if t == 'zero-shot':
            r.eventos[0].update(entrada=200, custo_usd=.0001815)
            r.custo_usd = .0001815
        if t == 'few-shot':
            r.final_ms = 4
        linhas.append(rodar.registrar(chave, r.model_dump(), casos))
    assert resumir(linhas)['candidato'] == 'cot'
    for l in linhas:
        if l['caso'] == 'D01' and l['repeticao'] == 2:
            l['execucao']['final']['campos'][PARCELA]['valor'] = 999
            l.update(rodar.registrar({k: l[k] for k in ('tecnica', 'caso', 'repeticao')},
                                     l['execucao'], casos))
            if l['tecnica'] == 'cot':
                assert not resumir(linhas)['tecnicas']['cot']['aprovada']
    s = resumir(linhas)
    assert s['candidato'] is None
    assert all(t['repeticoes']['1']['aprovada'] and t['repeticoes']['2']['motivos']
               for t in s['tecnicas'].values())


def test_falha_com_custo_nao_libera_campanha(campanha):
    rodar, _, _ = campanha
    _, casos, prompts = rodar.preparar()
    linhas = []
    for chave in rodar.matriz():
        r = rodar.extrair_preparado(casos[chave['caso']][0], chave['tecnica'], prompts)
        if not linhas:
            r.erro, r.primeira, r.final = 'Recusa', None, None
        linhas.append(rodar.registrar(chave, r.model_dump(), casos))
    s = rodar.resumir(linhas)
    assert s['gasto_usd'] == .007668 and s['candidato'] is None
    t = s['tecnicas'][linhas[0]['tecnica']]
    assert t['falha'] == 1 and t['execucoes'] == 24


def test_retomada_parcial_e_resumo_independente(campanha, monkeypatch, capsys):
    rodar, destino, chamadas = campanha
    salvar = rodar.salvar

    def apos_primeira(a, fd):
        salvar(a, fd)
        if a['execucoes']:
            raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(rodar, 'salvar', apos_primeira)
        with pytest.raises(KeyboardInterrupt):
            rodar.main(['dev'])
    with monkeypatch.context() as m:
        m.setattr(rodar, 'SEMENTE', 42)
        assert rodar.main(['dev']) == 2 and len(chamadas) == 1
    assert rodar.main(['dev']) == 0 and len(chamadas) == 72
    a = json.loads(destino.read_bytes())
    esperado = a.pop('resumo')
    destino.write_text(json.dumps(a))
    assert rodar.main(['dev']) == 2 and len(chamadas) == 72
    capsys.readouterr()
    assert rodar.main(['resumo']) == 0
    assert json.loads(capsys.readouterr().out) == esperado
