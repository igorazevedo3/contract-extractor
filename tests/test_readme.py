"""Os números publicados saem dos artefatos, nos dois idiomas e na demo."""

import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
NOMES = {'zero-shot': 'Zero-shot', 'few-shot': 'Few-shot', 'cot': 'CoT'}


def totais(arquivo, tecnica):
    xs = [x for x in json.loads((RAIZ / 'evals/resultados' / arquivo).read_bytes())['execucoes']
          if x['tecnica'] == tecnica]
    finais = [x['medicao']['final'] for x in xs]
    soma = lambda g, k: sum(v[k] for f in finais for v in f[g].values())  # noqa: E731
    return dict(campos=f"{soma('campos', 'acerto')}/{soma('campos', 'esperado')}",
                alertas=f"{soma('alertas', 'acerto')}/{soma('alertas', 'esperado')}",
                criticos=soma('campos', 'critico'), revisar=f"{sum(x['medicao']['revisar'] for x in xs)}/{len(xs)}",
                custo=sum(f['custo_usd'] for f in finais) / len(finais))


@pytest.mark.parametrize('arquivo,decimal', [('README.md', ','), ('README.en.md', '.')])
def test_tabela_confere_com_os_artefatos(arquivo, decimal):
    texto = (RAIZ / arquivo).read_text()
    for tecnica, nome in NOMES.items():
        d, h = totais('dev-03b3.json', tecnica), totais('final.json', tecnica)
        custo = f"{h['custo']:.4f}".replace('.', decimal)
        linha = [nome, d['campos'], h['campos'], h['alertas'], str(h['criticos']), h['revisar'], f'US$ {custo}']
        assert '| ' + ' | '.join(linha) + ' |' in texto.replace('**', ''), linha


def test_reprovacao_aparece_nos_dois_idiomas():
    assert not json.loads((RAIZ / 'evals/resultados/final.json').read_bytes())['resumo']['aprovado']
    assert 'reprovado' in (RAIZ / 'README.md').read_text()[:600].lower()
    assert 'failed' in (RAIZ / 'README.en.md').read_text()[:600].lower()


def test_demo_informa_o_mesmo_resultado():
    texto = (RAIZ / 'demo/conversa.py').read_text()
    for arquivo in ('dev-03b3.json', 'final.json'):
        assert totais(arquivo, 'few-shot')['campos'].replace('/', ' de ') in texto


def test_final_recalcula_com_h_arquivado(capsys):
    from evals import lancamento
    assert lancamento.main(['resumo']) == 1
    assert 'REPROVADO' in capsys.readouterr().out
