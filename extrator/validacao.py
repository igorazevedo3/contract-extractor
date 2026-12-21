"""Validação local das propostas, sem atribuir ao modelo decisões de estado."""

import re
from datetime import date

from .documento import localizar
from .precos import buscar_evidencias
from .schema import Alerta, Campo, CamposPropostos, Ficha, Pendencia


PARCELA = 'valor_parcela_centavos'
TOTAL = 'valor_total_centavos'
PRECOS = {PARCELA: 'parcela', TOTAL: 'total'}
MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split()
PERIODOS = {
    'unica': r'únic[ao]|à vista', 'mensal': r'mensal(?:idades?)?|mensais|cada mês',
    'trimestral': r'trimestral|trimestrais|cada trimestre', 'anual': r'anual|anuais|cada ano',
    'outra': r'(?:seman|quinzen|bimestr|semestr|diári)(?:al|ais|as?|os?)',
}
ALERTAS = {
    'multa': (r'\b(?:multa|penalidade|moratória)\b',),
    'renovacao_automatica': (r'\b(?:renov|prorrog)', r'automátic|automaticamente'),
    'rescisao_com_aviso': (r'\b(?:resci|extin|denúncia|encerr)', r'aviso|notificaç|comunicaç'),
}


def _cnpj(valor, trecho):
    if not re.fullmatch('[A-Z0-9]{12}[0-9]{2}', valor) or len(set(valor)) == 1:
        return False
    for tamanho in (12, 13):
        soma = sum((ord(c) - 48) * (2 + i % 8)
                   for i, c in enumerate(reversed(valor[:tamanho])))
        resto = soma % 11
        if (0 if resto < 2 else 11 - resto) != int(valor[tamanho]):
            return False
    padrao = r'\b([A-Z0-9]{2}\.?[A-Z0-9]{3}\.?[A-Z0-9]{3}/?[A-Z0-9]{4}-?\d{2})\b'
    return any(re.sub(r'[./-]', '', c) == valor for c in re.findall(padrao, trecho.upper()))


def _data(valor, trecho):
    try:
        d = date.fromisoformat(valor)
    except ValueError:
        return False
    if d.isoformat() != valor:
        return False
    mes = MESES[d.month - 1]
    formato = rf'0?{d.day}(?:/0?{d.month}/| de {mes} de ){d.year}|{valor}'
    return bool(re.search(rf'\b(?:{formato})\b', trecho, re.I))


def _papel_compativel(chave, bloco, posicao):
    rotulos = re.findall(r'\b(contratante|contratada|tomadora|prestadora)\b',
                         bloco.trecho[:posicao].lower())
    if not rotulos:
        return True
    contratante = rotulos[-1] in ('contratante', 'tomadora')
    return contratante == chave.endswith('contratante')


def _sustenta(chave, valor, evidencia, bloco, inicio):
    trecho = ' '.join(evidencia.trecho.split())
    if chave in PRECOS:
        papel = PRECOS[chave]
        return type(valor) is int and any(
            p['centavos'] == valor for p in buscar_evidencias(trecho).get(papel, [])
        )
    if not isinstance(valor, str) or not valor.strip():
        return False
    if chave.startswith('cnpj_'):
        if not _cnpj(valor, trecho):
            return False
        digitos = re.search(r'[./-]?'.join(valor), evidencia.trecho, re.I)
        return digitos and _papel_compativel(chave, bloco, inicio + digitos.start())
    if chave in ('inicio', 'fim'):
        return _data(valor, trecho)
    if chave == 'periodicidade':
        return valor in PERIODOS and re.search(rf'\b(?:{PERIODOS[valor]})\b', trecho, re.I)
    literal = re.search(r'\s+'.join(map(re.escape, valor.split())), evidencia.trecho)
    if literal and chave in ('contratante', 'contratada'):
        return _papel_compativel(chave, bloco, inicio + literal.start())
    return bool(literal)


def _aplicavel(tipo, evidencia, bloco, inicio):
    trecho = evidencia.trecho.lower()
    if not all(re.search(p, trecho) for p in ALERTAS[tipo]):
        return False
    # Incluir a negação mesmo quando a citação começa depois dela.
    antes = re.split(r'[.;!?]', bloco.trecho[:inicio])[-1].lower()
    contexto = antes + trecho
    if re.search(r'\b(?:sem|não|nenhum[ao]?|inexiste|dispensa|isenta)\b[^.;!?]{0,65}'
                 r'(?:multa|penalidade|moratória|renov|prorrog|aviso|notificaç|comunicaç)', contexto):
        return False
    return not re.search(r'(?:multa|renovação|aviso|notificação)\b[^.;!?]{0,25}'
                         r'(?:não (?:se aplica|será|é)|dispensad|inaplicável)', contexto)


def _quantidades(documento):
    numeros = 'zero uma duas três quatro cinco seis sete oito nove dez onze doze'.split()
    quantidades = set()
    for bloco in documento:
        for n in re.findall(r'\b(\w+)\s+(?:parcelas|mensalidades)\b', bloco.trecho.lower()):
            if n.isdecimal():
                quantidades.add(int(n))
            elif n in numeros:
                quantidades.add(numeros.index(n))
    return quantidades


def validar(documento, proposta, documento_id):
    campos, pendencias, alertas, divergencias = {}, [], [], []

    def registrar(alvo, motivo, evidencias, corrigir=True):
        pendencias.append(Pendencia(alvo=alvo, motivo=motivo, evidencias=evidencias))
        if corrigir:
            divergencias.append(alvo)
        if alvo in campos:
            campos[alvo] = Campo(valor=None, situacao='pendente', evidencias=evidencias)

    precos = buscar_evidencias('\n\n'.join(b.trecho for b in documento))
    for chave in CamposPropostos.model_fields:
        candidato = getattr(proposta, chave)
        valor = candidato.valor
        campos[chave] = Campo(valor=None, situacao='ausente', evidencias=[])
        encontrados = precos.get(PRECOS.get(chave), [])
        valores = {p['centavos'] for p in encontrados}
        fontes = [documento[p['paragrafo'] - 1] for p in encontrados]
        if len(valores) > 1:
            registrar(chave, 'conflito entre preços explícitos', fontes, valor is not None)
            continue
        if valor is None and not candidato.trechos and not valores:
            continue
        locais = [local for t in candidato.trechos for local in localizar(documento, t)]
        apoio = [e for e, b, i in locais if _sustenta(chave, valor, e, b, i)]
        if apoio and (chave not in PRECOS or valor in valores):
            campos[chave] = Campo(valor=valor, situacao='confirmado', evidencias=apoio)
        else:
            motivo = 'CNPJ inválido ou sem suporte' if chave.startswith('cnpj_') else 'valor ou trecho sem suporte'
            registrar(chave, motivo, fontes or [e for e, _, _ in locais])

    inicio, fim = campos['inicio'], campos['fim']
    if inicio.valor and fim.valor and inicio.valor > fim.valor:
        for chave in ('inicio', 'fim'):
            registrar(chave, 'datas invertidas', inicio.evidencias + fim.evidencias)
    parcela, total = campos[PARCELA], campos[TOTAL]
    quantidades = _quantidades(documento)
    if (parcela.valor is not None and total.valor is not None and len(quantidades) == 1
            and parcela.valor * quantidades.pop() != total.valor):
        for chave in PRECOS:
            registrar(chave, 'soma das parcelas difere do total', parcela.evidencias + total.evidencias)

    for chave in ('contratante', 'contratada', 'inicio'):
        if campos[chave].situacao == 'ausente':
            registrar(chave, 'informação crítica ausente', [], False)
    if all(campos[k].situacao == 'ausente' for k in PRECOS):
        registrar('documento', 'preço ausente', [], False)

    for tipo in ALERTAS:
        validas, rejeitadas = [], []
        for t in dict.fromkeys(getattr(proposta, tipo)):
            locais = list(localizar(documento, t))
            apoio = [e for e, b, i in locais if _aplicavel(tipo, e, b, i)]
            if apoio:
                validas.append(apoio[0])
            else:
                rejeitadas.append([e for e, _, _ in locais])
        if validas:
            alertas.append(Alerta(tipo=tipo, evidencias=validas))
        if rejeitadas:
            registrar(tipo, 'cláusula não localizada ou não aplicável',
                      [e for grupo in rejeitadas for e in grupo])

    ficha = Ficha(documento_id=documento_id, campos=campos, alertas=alertas,
                  pendencias=pendencias, estado='revisar' if pendencias else 'completo')
    return ficha, divergencias
