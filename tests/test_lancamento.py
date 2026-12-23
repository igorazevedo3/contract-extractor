"""Campanha final com um pacote fictício no lugar de H: D02–D09 renomeados."""

import json
from copy import deepcopy
from hashlib import sha256

import pytest

from evals import lancamento, rodar
from extrator.schema import Execucao

GRAVADAS = {(x['caso'], x['tecnica'], x['repeticao']): x['execucao']
            for x in json.loads((rodar.RAIZ / 'resultados/dev-03b3.json').read_bytes())['execucoes']}


def hash_de(dados):
    return sha256(dados).hexdigest()


def selar(pasta, monkeypatch):
    """Mesmo formato do manifesto reservado, visto só pelas chaves."""
    casos = []
    for i in range(1, 9):
        caso = f'H{i:02}'
        documento = next(p for p in pasta.glob(caso + '.*') if p.suffix != '.json')
        casos.append(dict(id=caso, familia=f'ficticia_{i}', documento=documento.name, gabarito=caso + '.json',
                          sha256_documento=hash_de(documento.read_bytes()),
                          sha256_gabarito=hash_de((pasta / f'{caso}.json').read_bytes())))
    dados = json.dumps(dict(guia='REVISAO.md', sha256_guia=hash_de((pasta / 'REVISAO.md').read_bytes()),
                            casos=casos)).encode()
    (pasta / 'manifesto.json').write_bytes(dados)
    monkeypatch.setattr(lancamento, 'COMPROMISSO', hash_de(dados))


@pytest.fixture
def pacote(tmp_path, monkeypatch):
    pasta = tmp_path / 'H'
    pasta.mkdir()
    for i in range(1, 9):
        origem = rodar.RAIZ / f'dev/D{i + 1:02}'
        g = json.loads(origem.with_suffix('.json').read_bytes())
        g.update(id=f'H{i:02}', familia=f'ficticia_{i}')
        (pasta / f'H{i:02}.json').write_text(json.dumps(g))
        sufixo = '.pdf' if origem.with_suffix('.pdf').exists() else '.txt'
        (pasta / f'H{i:02}{sufixo}').write_bytes(origem.with_suffix(sufixo).read_bytes())
    (pasta / 'REVISAO.md').write_text('guia')
    selar(pasta, monkeypatch)
    monkeypatch.setattr(lancamento, 'DESTINO', tmp_path / 'final.json')
    monkeypatch.setattr(lancamento, '_commit', lambda: 'a' * 40)
    monkeypatch.setattr(lancamento, '_ja_publicado', lambda: False)
    return pasta


@pytest.fixture
def api(monkeypatch, pacote):
    """Devolve a gravação de D correspondente; `trocas` altera uma combinação."""
    chamadas, trocas = [], {}
    ordem = list(lancamento.matriz())

    def fake(entrada, tecnica, prompts):
        chave = ordem[len(chamadas)]
        assert chave['tecnica'] == tecnica
        chamadas.append(chave)
        k = chave['caso'], tecnica, chave['repeticao']
        # As outras técnicas também usam a gravação do few-shot: aqui só importa a decisão.
        r = deepcopy(GRAVADAS[f"D{int(k[0][1:]) + 1:02}", 'few-shot', 1])
        return Execucao.model_validate(trocas.get(k, lambda x: x)(r))

    monkeypatch.setattr(lancamento, 'extrair_preparado', fake)
    return chamadas, trocas


def artefato():
    return json.loads(lancamento.DESTINO.read_bytes())


def rodar_final(pasta):
    return lancamento.main(['rodar', str(pasta)])


def test_matriz_48_unicas_e_alternadas():
    ordem = list(lancamento.matriz())
    assert ordem == list(lancamento.matriz()) and len(ordem) == 48
    assert len({tuple(c.values()) for c in ordem}) == 48
    assert {c['caso'] for c in ordem} == {f'H{i:02}' for i in range(1, 9)}
    assert len({c['tecnica'] for c in ordem[:3]}) == 3
    assert {ordem[i]['tecnica'] for i in (0, 3, 6)} == set(rodar.TECNICAS)


def test_aprovacao_completa_e_uso_unico(pacote, api, capsys):
    chamadas, _ = api
    assert rodar_final(pacote) == 0
    assert len(chamadas) == 48
    r = artefato()['resumo']
    assert r['aprovado'] and not r['motivos'] and r['candidato'] == 'few-shot' and r['faltantes'] == 0
    antes = lancamento.DESTINO.read_bytes()
    assert rodar_final(pacote) == 0
    assert lancamento.main(['resumo', str(pacote)]) == 0
    assert len(chamadas) == 48 and lancamento.DESTINO.read_bytes() == antes
    assert 'few-shot' in capsys.readouterr().out


def test_nao_repete_campanha_ja_publicada(pacote, api, monkeypatch):
    monkeypatch.setattr(lancamento, '_ja_publicado', lambda: True)
    assert rodar_final(pacote) == 2 and not api[0]


def errar(r):
    r['final']['campos']['cnpj_contratante']['valor'] = '99783001000117'
    return r


def omitir(r):
    for k in ('objeto',):
        r['final']['campos'][k] = {'valor': None, 'situacao': 'ausente', 'evidencias': []}
    return r


def test_erro_critico_em_uma_repeticao_reprova(pacote, api):
    api[1]['H03', 'few-shot', 2] = errar
    assert rodar_final(pacote) == 1
    r = artefato()['resumo']
    reps = r['tecnicas']['few-shot']['repeticoes']
    assert reps['1']['aprovada'] and not reps['2']['aprovada']
    assert 'cnpj_contratante: valor incorreto proibido' in reps['2']['motivos']
    assert not r['aprovado'] and r['motivos']


def test_limite_por_campo_em_uma_repeticao_reprova(pacote, api):
    for caso in ('H01', 'H03'):
        api[1][caso, 'few-shot', 1] = omitir
    assert rodar_final(pacote) == 1
    assert 'objeto: acerto < 80% ou N/A' in artefato()['resumo']['tecnicas']['few-shot']['repeticoes']['1']['motivos']


def test_outra_tecnica_nao_salva_nem_derruba_o_candidato(pacote, api):
    api[1]['H03', 'cot', 1] = errar
    assert rodar_final(pacote) == 0
    r = artefato()['resumo']
    assert r['aprovado'] and not r['tecnicas']['cot']['aprovada']


def falhar(r):
    return dict(r, final=None, erro='Falha na API OpenAI: teste.')


def test_falha_para_e_reprova_sem_repetir(pacote, api):
    chamadas, trocas = api
    trocas['H03', 'few-shot', 1] = falhar
    assert rodar_final(pacote) == 2  # Para logo depois da falha, para Igor decidir.
    n = len(chamadas)
    assert n < 48 and artefato()['execucoes'][-1]['execucao']['erro']
    assert rodar_final(pacote) == 1  # A retomada segue da próxima e a falha conta.
    assert len(chamadas) == 48 and not artefato()['resumo']['aprovado']


def test_telemetria_ausente_reserva_e_reprova(pacote, api):
    def sem_custo(r):
        r['eventos'][0].update(custo_usd=None, saida=None)
        return dict(falhar(r), custo_usd=None)

    api[1]['H03', 'few-shot', 1] = sem_custo
    assert rodar_final(pacote) == 2
    assert artefato()['resumo']['reserva_usd'] == .01
    assert rodar_final(pacote) == 1
    r = artefato()['resumo']
    assert not r['aprovado'] and r['gasto_usd'] is None


def test_pausa_por_gasto(pacote, api, monkeypatch):
    monkeypatch.setattr(lancamento, 'LIMITE', 1.03)
    assert rodar_final(pacote) == 2
    n = len(api[0])
    assert 0 < n < 48
    assert rodar_final(pacote) == 2 and len(api[0]) == n


def test_interrupcao_durante_chamada_bloqueia_reenvio(pacote, api, monkeypatch):
    def cair(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(lancamento, 'extrair_preparado', cair)
    with pytest.raises(KeyboardInterrupt):
        rodar_final(pacote)
    assert artefato()['em_curso']
    assert rodar_final(pacote) == 2


def test_artefato_alterado_bloqueia(pacote, api):
    assert rodar_final(pacote) == 0
    a = artefato()
    a['execucoes'][0]['execucao']['custo_usd'] = 0
    lancamento.DESTINO.write_text(json.dumps(a))
    assert lancamento.main(['resumo', str(pacote)]) == 2


@pytest.mark.parametrize('mudar', [
    lambda p: (p / 'H02.txt').write_text('outro contrato'),
    lambda p: (p / 'H02.txt').unlink(),
    lambda p: (p / 'REVISAO.md').write_text('outro guia'),
    lambda p: (p / 'extra.txt').write_text('x'),
    lambda p: (p / 'manifesto.json').write_bytes((p / 'manifesto.json').read_bytes() + b' '),
    lambda p: (p / 'manifesto.json').unlink(),
])
def test_pacote_divergente_bloqueia_antes_da_api(pacote, api, mudar):
    mudar(pacote)
    assert lancamento.main(['conferir', str(pacote)]) == 2
    assert rodar_final(pacote) == 2
    assert not api[0] and not lancamento.DESTINO.exists()


def test_gabarito_fora_do_formato_bloqueia(pacote, api, monkeypatch, capsys):
    g = json.loads((pacote / 'H04.json').read_bytes())
    g['evidencias']['objeto'] = ['trecho secreto que não existe']
    (pacote / 'H04.json').write_text(json.dumps(g))
    selar(pacote, monkeypatch)
    assert rodar_final(pacote) == 2 and not api[0]
    saida = capsys.readouterr()
    assert 'H04' in saida.err and 'secreto' not in saida.out + saida.err


def test_conferir_nao_mostra_conteudo(pacote, api, capsys):
    assert lancamento.main(['conferir', str(pacote)]) == 0
    saida = capsys.readouterr()
    texto = saida.out + saida.err
    assert '8 contratos' in texto and not api[0] and not lancamento.DESTINO.exists()
    for i in range(1, 9):
        for v in json.loads((pacote / f'H{i:02}.json').read_bytes())['campos'].values():
            assert not isinstance(v, str) or len(v) < 8 or v not in texto


def test_candidato_diferente_do_aprovado_bloqueia(pacote, api, monkeypatch):
    original = rodar.preparar

    def outro():
        config, casos, prompts = original()
        return dict(config, prompts_sha256=dict(config['prompts_sha256'], **{'few-shot': '0' * 64})), casos, prompts

    monkeypatch.setattr(rodar, 'preparar', outro)
    assert rodar_final(pacote) == 2 and not api[0]


def test_codigo_nao_commitado_bloqueia(pacote, api, monkeypatch):
    def sujo():
        raise lancamento.Bloqueio('Há mudanças sem commit.')

    monkeypatch.setattr(lancamento, '_commit', sujo)
    assert rodar_final(pacote) == 2 and not api[0]


def test_retomada_em_outro_commit_bloqueia(pacote, api, monkeypatch):
    api[1]['H03', 'few-shot', 1] = falhar
    assert rodar_final(pacote) == 2
    n = len(api[0])
    monkeypatch.setattr(lancamento, '_commit', lambda: 'b' * 40)
    assert rodar_final(pacote) == 2 and len(api[0]) == n


def test_compromisso_e_o_do_manifesto():
    assert lancamento.COMPROMISSO == json.loads((rodar.RAIZ / 'manifesto.json').read_bytes())['reservado_sha256']
