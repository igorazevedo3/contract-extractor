import json
from hashlib import sha256

import pytest

from evals import rodar
from extrator.schema import Execucao


@pytest.fixture
def par(tmp_path, monkeypatch):
    base = tmp_path / 'dev.json'
    base.write_bytes(rodar.DESTINO.read_bytes())
    monkeypatch.setattr(rodar, 'DESTINO', base)
    chamadas = []

    def fake(entrada, tecnica, prompts):
        chamadas.append(tecnica)
        e = dict(etapa='extracao', entrada=1200000, cache=0, saida=0, latencia_ms=1, custo_usd=.9)
        return Execucao(erro='falha', eventos=[e], primeira_ms=2, final_ms=3, custo_usd=.9)

    monkeypatch.setattr(rodar, 'extrair_preparado', fake)
    return base, tmp_path / 'dev-03b3.json', chamadas


def test_original_offline_imutavel(par, capsys):
    base, nova, chamadas = par
    assert rodar.main(['resumo']) == 0
    assert json.loads(capsys.readouterr().out)['gasto_usd'] == .28385805
    assert rodar.main(['dev']) == 1
    assert not chamadas and not nova.exists()
    assert sha256(base.read_bytes()).hexdigest() == 'b637ac1b4589d41ddf4fbf5e03d2fd57c0862fe4ab46a68398635d438597e9b3'


def test_integridade(par):
    base, nova, chamadas = par
    base.write_bytes(base.read_bytes() + b' ')
    for modo in ('dev-03b3', 'resumo', 'comparar', 'dev'):
        assert rodar.main([modo]) == 2
    assert not chamadas and not nova.exists()


@pytest.mark.parametrize('incompleta', [True, False])
def test_pausa_acumulada_e_retomada(par, monkeypatch, incompleta):
    base, nova, chamadas = par
    fake = rodar.extrair_preparado

    def executar(*args):
        r = fake(*args)
        if incompleta:
            r.eventos[0]['cache'] = None
        return r

    monkeypatch.setattr(rodar, 'extrair_preparado', executar)
    for _ in range(2):
        assert rodar.main(['dev-03b3']) == 2
    assert len(chamadas) == 1
    assert json.loads(nova.read_bytes())['resumo']['gasto_usd'] == (None if incompleta else .9)
    assert rodar.main(['dev-03b3', '0']) == 2
    assert rodar.main(['comparar']) == 2
    assert len(chamadas) == 1


def test_retomada_e_comparacao(par, monkeypatch, capsys):
    base, nova, chamadas = par
    original = json.loads(base.read_bytes())
    linhas = original['execucoes']

    def replay(entrada, tecnica, prompts):
        i = len(chamadas)
        linha = linhas[i]
        assert tecnica == linha['tecnica']
        chamadas.append(tecnica)
        r = Execucao.model_validate(linha['execucao'])
        if i == 0:
            r.final = None
            r.erro = 'falha'
        return r

    monkeypatch.setattr(rodar, 'extrair_preparado', replay)
    salvar = rodar.salvar

    def parar(*args, **kwargs):
        salvar(*args, **kwargs)
        if chamadas:
            raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(rodar, 'salvar', parar)
        with pytest.raises(KeyboardInterrupt):
            rodar.main(['dev-03b3'])
    with monkeypatch.context() as m:
        m.setattr(rodar, 'EXTRACAO', 'alterada')
        assert rodar.main(['dev-03b3']) == 2 and len(chamadas) == 1
    assert rodar.main(['dev-03b3']) == 1 and len(chamadas) == 72
    capsys.readouterr()
    assert rodar.main(['resumo-03b3']) == 0
    resumo = json.loads(capsys.readouterr().out)
    assert rodar.main(['comparar']) == 0
    c = json.loads(capsys.readouterr().out)
    assert c['nova'] == resumo and c['original'] == original['resumo']
    assert c['acumulado_usd'] == .97702615
    assert len(c['pares']) == 72 and len(chamadas) == 72
    p = c['pares'][0]
    assert p['caso'] == linhas[0]['caso'] and p['final']['nova']['falha']
    assert p['primeira']['perdas'] == []
    assert p['final']['perdas'] == [k for grupo in ('campos', 'alertas')
                                    for k, v in linhas[0]['medicao']['final'][grupo].items() if v['acerto']]
    dados = json.loads(nova.read_bytes())
    dados['execucoes'][0]['execucao']['erro'] = 'alterado'
    nova.write_text(json.dumps(dados))
    assert rodar.main(['comparar']) == 2


def test_link_para_original(par):
    base, nova, chamadas = par
    nova.symlink_to(base)
    assert rodar.main(['dev-03b3']) == 2 and not chamadas and nova.is_symlink()


def test_argumento_nao_substitui_gasto(par):
    _, nova, chamadas = par
    config, casos, prompts = rodar.preparar()
    config.update(original_sha256='falso', gasto_anterior_usd=-1)
    with pytest.raises(ValueError):
        rodar.executar(-1, config, casos, list(rodar.matriz()), prompts)
    assert not nova.exists() and not chamadas


@pytest.mark.parametrize('lote', ['dev-03b.json', 'dev-03b2.json'])
def test_lotes_anteriores_imutaveis_e_somados(par, tmp_path, monkeypatch, lote):
    _, nova, chamadas = par
    pasta = rodar.PUBLICADO.parent
    antes = {n: (pasta / n).read_bytes() for n in rodar.ANTERIORES}
    assert {n: sha256(b).hexdigest() for n, b in antes.items()} == rodar.ANTERIORES
    for modo in ('dev-03b', 'resumo-03b', 'dev-03b2', 'resumo-03b2'):
        assert rodar.main([modo]) == 2
    assert not chamadas and not nova.exists()
    # 0,28385805 + 0,04677675 + 0,3525333 conhecidos + 0,01 de reserva pela busca sem custo.
    assert rodar.main(['dev-03b3']) == 2 and len(chamadas) == 1
    config = json.loads(nova.read_bytes())['config']
    assert config['gasto_anterior_usd'] == .6931681 and config['limite_usd'] == 1.5 and config['tentativas']['maximo'] == 3
    assert all((pasta / n).read_bytes() == b for n, b in antes.items())
    copia = tmp_path / 'copia'
    copia.mkdir()
    for n, b in antes.items():
        (copia / n).write_bytes(b + (b' ' if n == lote else b''))
    monkeypatch.setattr(rodar, 'PUBLICADO', copia / 'dev.json')
    nova.unlink()
    assert rodar.main(['dev-03b3']) == 2 and len(chamadas) == 1 and not nova.exists()


def test_tentativas_sem_custo_consomem_reserva(par, monkeypatch, capsys):
    _, nova, chamadas = par

    def fake(entrada, tecnica, prompts):
        chamadas.append(tecnica)
        falha = dict(tipo='APITimeoutError', status=None, latencia_ms=1)
        e = dict(etapa='extracao', entrada=520000, cache=0, saida=0, latencia_ms=1, custo_usd=.39,
                 falhas=[falha, falha])
        return Execucao(erro='falha', eventos=[e], primeira_ms=2, final_ms=3, custo_usd=.39)

    monkeypatch.setattr(rodar, 'extrair_preparado', fake)
    # Conhecido: 1,4732. Com a reserva das quatro tentativas sem custo: 1,5132.
    for _ in range(2):
        assert rodar.main(['dev-03b3']) == 2 and len(chamadas) == 2
    assert json.loads(nova.read_bytes())['resumo']['gasto_usd'] == .78
    assert 'reserva US$ 0.04' in capsys.readouterr().out
