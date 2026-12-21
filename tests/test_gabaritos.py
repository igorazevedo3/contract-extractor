import json
import re
from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from pypdf import PdfReader


RAIZ = Path(__file__).resolve().parents[1] / 'evals'
DEV = tuple(f'D{i:02}' for i in range(1, 13))
PUBLICOS = ('D10', 'D11', 'D12')
EXEMPLOS = ('E01', 'E02')
PARCELA = 'valor_parcela_centavos'
TOTAL = 'valor_total_centavos'
CAMPOS = {
    'contratante', 'contratada', 'cnpj_contratante', 'cnpj_contratada',
    'objeto', 'inicio', 'fim', PARCELA, TOTAL, 'periodicidade', 'pagamento',
}
ALERTAS = {'multa', 'renovacao_automatica', 'rescisao_com_aviso'}


def test_documentos_e_gabaritos_congelados():
    caminho = RAIZ / 'manifesto.json'
    assert caminho.is_file(), 'Falta o compromisso de integridade aprovado'
    manifesto = json.loads(caminho.read_text('utf-8'), object_pairs_hook=sem_duplicatas)
    assert re.fullmatch('[0-9a-f]{64}', manifesto['reservado_sha256'])
    for pasta, casos in [('dev', DEV), ('exemplos', EXEMPLOS)]:
        arquivos = manifesto[pasta]
        assert arquivos.keys() == {p.name for p in (RAIZ / pasta).iterdir()}
        assert {Path(nome).stem for nome in arquivos} == set(casos)
        for nome, digest in arquivos.items():
            assert sha256((RAIZ / pasta / nome).read_bytes()).hexdigest() == digest, nome


def sem_duplicatas(pares):
    resultado = {}
    for chave, valor in pares:
        assert chave not in resultado, f'Chave JSON repetida: {chave}'
        resultado[chave] = valor
    return resultado


def ler(caso):
    base = RAIZ / ('dev' if caso in DEV else 'exemplos') / caso
    txt, dados = base.with_suffix('.txt'), base.with_suffix('.json')
    faltam = [p.name for p in (txt, dados) if not p.is_file()]
    assert not faltam, f'Arquivos ausentes: {faltam}'
    return txt.read_text('utf-8'), json.loads(
        dados.read_text('utf-8'), object_pairs_hook=sem_duplicatas
    )


def validar_valor(chave, valor, texto):
    if chave in (PARCELA, TOTAL):
        assert type(valor) is int, chave
        return
    assert isinstance(valor, str) and valor.strip(), chave
    if chave in ('inicio', 'fim'):
        assert date.fromisoformat(valor).isoformat() == valor
    elif chave.startswith('cnpj_'):
        assert re.fullmatch(r'[A-Z0-9]{12}[0-9]{2}', valor)
    elif chave == 'periodicidade':
        assert valor in {'unica', 'mensal', 'trimestral', 'anual', 'outra'}
    elif chave in ('objeto', 'pagamento'):
        assert valor in texto, chave


@pytest.mark.parametrize('caso', DEV + EXEMPLOS)
def test_integridade(caso):
    texto, g = ler(caso)
    assert texto.strip()
    assert g.keys() == {
        'id', 'origem', 'familia', 'fonte', 'permissao',
        'campos', 'evidencias', 'conflitos', 'alertas',
    }
    assert g['id'] == caso
    assert g['origem'] == ('publico' if caso in PUBLICOS else 'sintetico')
    if caso in PUBLICOS:
        assert 'https://' in g['fonte'] and 'CC BY-ND' in g['permissao']
    for chave in ('familia', 'fonte', 'permissao'):
        assert isinstance(g[chave], str) and g[chave].strip(), chave

    campos = g['campos']
    assert campos.keys() == CAMPOS
    presentes = {k for k, v in campos.items() if v is not None}
    for chave in presentes:
        validar_valor(chave, campos[chave], texto)
    if {'inicio', 'fim'} <= presentes:
        assert campos['inicio'] <= campos['fim']

    assert isinstance(g['conflitos'], list)
    conflitos = set(g['conflitos'])
    assert len(conflitos) == len(g['conflitos'])
    assert conflitos <= CAMPOS - presentes
    assert g['evidencias'].keys() == presentes | conflitos
    assert g['alertas'].keys() <= ALERTAS
    for grupo in ('evidencias', 'alertas'):
        for chave, trechos in g[grupo].items():
            assert isinstance(trechos, list) and trechos, chave
            for trecho in trechos:
                assert isinstance(trecho, str) and trecho.strip(), chave
                assert trecho in texto, (chave, trecho)


def test_pdf_preserva_conteudo_da_transcricao():
    paginas = PdfReader(RAIZ / 'dev/D09.pdf').pages
    texto = ' '.join(pagina.extract_text() for pagina in paginas)
    assert texto.split() == ler('D09')[0].split()


def test_precos_da_prova_de_risco():
    d1, d2, d3 = (ler(c)[1] for c in ('D01', 'D02', 'D03'))
    assert d1['campos']['periodicidade'] == 'mensal'
    assert d1['campos'][PARCELA] == 320_000
    assert d1['campos'][TOTAL] == 3_840_000
    assert d2['campos'][PARCELA] == 87_550
    assert d2['campos'][TOTAL] is None and TOTAL not in d2['conflitos']
    assert PARCELA in d3['conflitos']
    candidatos = ' '.join(d3['evidencias'][PARCELA])
    assert '1.480,00' in candidatos and '1.840,00' in candidatos


def test_cobertura_dev():
    dev = {caso: ler(caso)[1] for caso in DEV}
    assert any(not g['alertas'] for g in dev.values())
    for chave in CAMPOS:
        presentes = sum(g['campos'][chave] is not None for g in dev.values())
        assert presentes >= 3, (chave, presentes)
    for tipo in ALERTAS:
        positivos = sum(tipo in g['alertas'] for g in dev.values())
        assert 3 <= positivos <= len(DEV) - 3, (tipo, positivos)


def test_exemplos_independentes():
    dev = [ler(caso) for caso in DEV]
    familias = {g['familia'].strip().casefold() for _, g in dev}
    textos = {' '.join(t.split()).casefold() for t, _ in dev}
    for caso in EXEMPLOS:
        texto, g = ler(caso)
        familia = g['familia'].strip().casefold()
        normalizado = ' '.join(texto.split()).casefold()
        assert familia not in familias and normalizado not in textos, caso
        familias.add(familia)
        textos.add(normalizado)
