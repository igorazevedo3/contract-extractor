"""Pontuação determinística das duas saídas, sem revisão humana."""

import re
from math import ceil, isclose, isfinite
from statistics import median

from extrator.documento import localizar
from extrator.prompts import TECNICAS, TIPOS
from extrator.schema import CamposPropostos


CAMPOS = tuple(CamposPropostos.model_fields)
CRITICOS = set(CAMPOS) - {'objeto', 'pagamento', 'periodicidade'}
DATAS = {'inicio', 'fim'}
ROTULOS = {'cnpj_contratante': 'cnpj', 'cnpj_contratada': 'cnpj',
           'inicio': 'vigência', 'fim': 'vigência',
           'valor_total_centavos': 'valor total', 'valor_parcela_centavos': 'parcela'}
TOKENS = ('entrada', 'cache', 'saida')
TARIFA = {'data': '2026-03-17', 'entrada': .75, 'cache': .075, 'saida': 4.50}


def normalizar(v):
    return ' '.join(v.casefold().split()) if isinstance(v, str) else v


def _so_forma(chave, valor, esperado):
    if not isinstance(valor, str) or not isinstance(esperado, str):
        return False
    if normalizar(valor) == normalizar(esperado):
        return False
    palavras = re.findall(r'\w+', normalizar(valor))
    alvo = re.findall(r'\w+', normalizar(esperado))
    rotulos = [chave.split('_')]
    if chave in ROTULOS:
        rotulos.append(ROTULOS[chave].split())
    return palavras == alvo or any(palavras == r + alvo for r in rotulos)


def _evidencias(documento, citas, aceitas):
    # Na ficha também exigir que a referência aponte para a ocorrência real.
    aceita = False
    for cita in citas:
        bruto = isinstance(cita, str)
        trecho = cita if bruto else cita['trecho']
        if not any(bruto or e.model_dump() == cita for e, _, _ in localizar(documento, trecho)):
            return False, False
        aceita |= any(normalizar(a) in normalizar(trecho) for a in aceitas)
    return bool(citas), aceita


def pontuar(g, documento, dados, final):
    origem = (dados['campos'] if final else dados) if dados else {}
    alertas = {a['tipo']: a['evidencias'] for a in dados['alertas']} if final and dados else origem
    valido = dados is not None
    if final and dados:
        valido &= set(origem) == set(CAMPOS) and len(alertas) == len(dados['alertas'])
    localizavel = True
    campos, riscos = {}, {}
    for k in CAMPOS:
        item = origem.get(k, {})
        valor, alvo = item.get('valor'), g['campos'][k]
        esperado = alvo is not None
        previsto = valor is not None
        if final:
            confirmado = item.get('situacao') == 'confirmado'
            valido &= confirmado == previsto
            previsto = confirmado
        citas = item.get('evidencias' if final else 'trechos', [])
        local, aceita = _evidencias(documento, citas, g['evidencias'].get(k, []))
        localizavel &= not previsto or local
        errado = previsto and (valor != alvo if k in DATAS else normalizar(valor) != normalizar(alvo))
        campos[k] = dict(esperado=esperado, previsto=previsto, conflito=k in g['conflitos'],
                         acerto=previsto and esperado and not errado and aceita,
                         omissao=esperado and not previsto, erro_valor=errado,
                         rotulo_pontuacao=errado and _so_forma(k, valor, alvo),
                         erro_evidencia=previsto and not aceita,
                         critico=errado and (not esperado or k in CRITICOS))
    for tipo in TIPOS:
        citas = alertas.get(tipo, [])
        previsto = tipo in alertas if final else bool(citas)
        local, aceita = _evidencias(documento, citas, g['alertas'].get(tipo, []))
        localizavel &= not previsto or local
        riscos[tipo] = dict(esperado=tipo in g['alertas'], previsto=previsto, acerto=aceita)
    return dict(valida=valido, localizavel=valido and localizavel, campos=campos, alertas=riscos)


def _numero(x):
    return isinstance(x, (int, float)) and isfinite(x) and x >= 0


def _chamada(e):
    if not all(type(e.get(k)) is int and e[k] >= 0 for k in TOKENS):
        return False
    custo = (sum(e[k] * TARIFA[k] for k in TOKENS) - e['cache'] * TARIFA['entrada']) / 1e6
    return (e['cache'] <= e['entrada'] and _numero(e.get('latencia_ms'))
            and _numero(e.get('custo_usd')) and isclose(e['custo_usd'], custo))


def medir(g, documento, r):
    eventos = r['eventos']
    ficha = r['final'] or {}
    m = dict(falha=bool(r['erro'] or not r['primeira'] or not ficha),
             revisar=ficha.get('estado') == 'revisar', pendencias=len(ficha.get('pendencias', [])),
             busca=any(e['etapa'] == 'busca' for e in eventos))
    for fase, chamadas in [('primeira', eventos[:1]), ('final', eventos)]:
        p = pontuar(g, documento, r[fase], fase == 'final')
        tempo = r[fase + '_ms']
        ok = bool(chamadas) and all(map(_chamada, chamadas)) and _numero(tempo)
        if ok and fase == 'final':
            etapas = [e['etapa'] for e in chamadas]
            ok = (etapas == ['extracao', 'busca', 'correcao'][:len(etapas)]
                  and (m['falha'] or len(etapas) != 2) and m['primeira']['telemetria']
                  and tempo >= r['primeira_ms'] and _numero(r['custo_usd'])
                  and isclose(r['custo_usd'], sum(e['custo_usd'] for e in chamadas)))
        p.update(telemetria=ok, ms=tempo, chamadas=len(chamadas))
        for k in (*TOKENS, 'custo_usd'):
            p[k] = sum(e[k] for e in chamadas) if ok else None
        m[fase] = p
    return m


def taxas(acertos, previstos, esperados):
    return dict(acertos=acertos, previstos=previstos, esperados=esperados,
                fp=previstos - acertos, fn=esperados - acertos,
                precisao=acertos / previstos if previstos else None,
                cobertura=acertos / esperados if esperados else None)


def _contar(itens):
    totais = {k: sum(i[k] for i in itens) for k in itens[0]} if itens else {}
    t = taxas(*(totais.pop(k, 0) for k in ('acerto', 'previsto', 'esperado')))
    return {**t, **totais}


def _fase(pontos):
    tempos = sorted(p['ms'] for p in pontos if _numero(p['ms']))
    s = dict(validas=sum(p['valida'] for p in pontos),
             localizaveis=sum(p['localizavel'] for p in pontos),
             sem_telemetria=sum(not p['telemetria'] for p in pontos),
             chamadas=sum(p['chamadas'] for p in pontos),
             mediana_ms=median(tempos) if tempos else None,
             p95_ms=tempos[ceil(.95 * len(tempos)) - 1] if tempos else None)
    for k in (*TOKENS, 'custo_usd'):
        s[k] = None if s['sem_telemetria'] else round(sum(p[k] for p in pontos), 9)
    s['custo_medio_usd'] = s['custo_usd'] / len(pontos) if pontos and not s['sem_telemetria'] else None
    s['campos'] = {k: _contar([p['campos'][k] for p in pontos]) for k in CAMPOS}
    s['alertas'] = {k: _contar([p['alertas'][k] for p in pontos]) for k in TIPOS}
    s['global'] = _contar([a for p in pontos for a in p['alertas'].values()])
    return s


def reprovar(s):
    f = s['final']
    motivos = []
    if s['execucoes'] != 12 or s['falha'] or f['validas'] != 12:
        motivos.append('execuções incompletas ou inválidas')
    if f['localizaveis'] != f['validas']:
        motivos.append('evidência não localizada')
    if f['sem_telemetria']:
        motivos.append('telemetria incompleta')
    elif (f['custo_medio_usd'] or 0) > .05:
        motivos.append('custo médio > US$ 0,05')
    for k, c in f['campos'].items():
        if (c['cobertura'] or 0) < .8:
            motivos.append(f'{k}: acerto < 80% ou N/A')
        if c.get('critico'):
            motivos.append(f'{k}: valor incorreto proibido')
    for taxa in ('precisao', 'cobertura'):
        if (f['global'][taxa] or 0) < .9:
            motivos.append(f'alertas: {taxa} < 90% ou N/A')
    for tipo, a in f['alertas'].items():
        if (a['cobertura'] or 0) < .75:
            motivos.append(f'{tipo}: cobertura < 75% ou N/A')
    return motivos


def agregar(medicoes):
    s = {k: sum(m[k] for m in medicoes) for k in ('falha', 'revisar', 'pendencias', 'busca')}
    s.update(execucoes=len(medicoes), mudancas={})
    for fase in ('primeira', 'final'):
        s[fase] = _fase([m[fase] for m in medicoes])
    for grupo, chaves in [('campos', CAMPOS), ('alertas', TIPOS)]:
        for k in chaves:
            delta = [m['final'][grupo][k]['acerto'] - m['primeira'][grupo][k]['acerto']
                     for m in medicoes]
            s['mudancas'][k] = dict(recuperados=delta.count(1), regressoes=delta.count(-1))
    return s


def resumir(linhas):
    tecnicas, aprovadas = {}, []
    for tecnica in TECNICAS:
        grupo = [l for l in linhas if l['tecnica'] == tecnica]
        s = agregar([l['medicao'] for l in grupo])
        tecnicas[tecnica] = s
        s['excertos'] = agregar([l['medicao'] for l in grupo if l['caso'] in ('D10', 'D11', 'D12')])
        s['repeticoes'] = {}
        for rep in (1, 2):
            parte = [l for l in grupo if l['repeticao'] == rep]
            r = agregar([l['medicao'] for l in parte])
            r['excertos'] = agregar([l['medicao'] for l in parte if l['caso'] >= 'D10'])
            r['motivos'] = reprovar(r)
            r['aprovada'] = not r['motivos']
            s['repeticoes'][str(rep)] = r
        s['aprovada'] = all(r['aprovada'] for r in s['repeticoes'].values())
        if s['aprovada']:
            aprovadas.append(tecnica)

    def ordem(t):
        final = tecnicas[t]['final']
        return final['custo_medio_usd'], final['mediana_ms'], TECNICAS.index(t)

    finais = [l['medicao']['final'] for l in linhas]
    gasto = _fase(finais)['custo_usd']
    motivos = []
    if len(linhas) != 72:
        motivos.append('matriz incompleta')
    if gasto is None:
        motivos.append('telemetria incompleta')
    if any(t['falha'] for t in tecnicas.values()):
        motivos.append('falha em execução obrigatória')
    if not aprovadas:
        motivos.append('nenhuma técnica aprovada nas duas repetições')
    return dict(tecnicas=tecnicas, gasto_usd=gasto, faltantes=72 - len(linhas), motivos=motivos,
                candidato=None if motivos else min(aprovadas, key=ordem))
