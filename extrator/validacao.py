"""Validação local das propostas, sem atribuir ao modelo decisões de estado."""

import re
from datetime import date

from .documento import localizar
from .precos import BRL, ROTULO, buscar_evidencias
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


def _localizar(documento, trecho):
    # O modelo às vezes marca com reticências o corte nas bordas. O miolo segue literal.
    locais = list(localizar(documento, trecho))
    return locais or list(localizar(documento, re.sub(
        r'^\s*(?:\.{3}|…)|(?:\.{3}|…)\s*$', '', trecho)))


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


def _data(chave, valor, evidencia, bloco, inicio):
    try:
        d = date.fromisoformat(valor)
    except ValueError:
        return False
    if d.isoformat() != valor:
        return False
    mes = MESES[d.month - 1]
    formato = rf'0?{d.day}(?:/0?{d.month}/|\s+de\s+{mes}\s+de\s+){d.year}|{valor}'
    for data in re.finditer(rf'\b(?:{formato})\b', evidencia.trecho, re.I):
        antes = bloco.trecho[:inicio + data.start()]
        # Limitar o rótulo à data atual, inclusive em intervalos com duas datas.
        contexto = re.split(r'[.;!?\d]', antes.lower())[-1]
        if re.search(r'\d{4}\s+(?:a|até)\s*$', antes, re.I):
            if chave == 'fim':
                return True
            continue
        rotulos = re.findall(r'\b(início|inicio|inicial|fim|término|termino|final|encerramento)\b', contexto)
        if not rotulos and re.search(r'\b(?:assinatura|assinad[ao]|emissão|vencimento)\b', contexto):
            continue
        if not rotulos and re.search(r'\b(?:vigência|vigora|entra em vigor)\b', contexto):
            rotulos = ['fim' if re.search(r'\baté\s*$', contexto) else 'inicio']
        if not rotulos or (rotulos[-1] in ('início', 'inicio', 'inicial')) == (chave == 'inicio'):
            return True
    return False


PAPEL = r'contratante|contratad[ao]|tomador[ao]?|prestador[ao]?|provedor[ao]?|cliente'


def _papel_compativel(chave, bloco, posicao):
    rotulos = re.findall(rf'\b({PAPEL}|contrata)\b', bloco.trecho[:posicao].lower())
    if not rotulos and re.search(r'\bcontrata\b', bloco.trecho[posicao:], re.I):
        return chave.endswith('contratante')
    if not rotulos:
        return True
    contratante = rotulos[-1] in ('contratante', 'tomadora', 'tomador', 'cliente')
    return contratante == chave.endswith('contratante')


def _recortar(chave, valor):
    if not isinstance(valor, str):
        return valor
    if chave in ('contratante', 'contratada'):
        entidade = r'parte|empresa|administração(?:\s+pública)?'
        papel = rf'(?:(?:{entidade})\s+)?(?:{PAPEL})(?:\s+de\s+serviços)?'
        # Um papel sem artigo nem separador pode iniciar a razão social.
        prefixo = rf'^(?:(?:[oa]\s+)?{papel}\s*[:–—-]\s*|[oa]\s+{papel}\s+)'
        generico = rf'(?:[oa]\s+)?(?:{papel}|{entidade})[.:]?'
        if re.fullmatch(generico, valor.strip(), re.I):
            return None
        valor = re.sub(prefixo, '', valor.strip(), flags=re.I)
        if re.fullmatch(generico, valor, re.I):
            return None
    if chave.startswith('cnpj_') and re.fullmatch(
            r'[A-Z0-9]{2}\.[A-Z0-9]{3}\.[A-Z0-9]{3}/[A-Z0-9]{4}-\d{2}', valor):
        # Só o formato oficial. Dígitos e papel continuam conferidos contra o trecho.
        valor = re.sub(r'[./-]', '', valor)
    if chave == 'objeto':
        valor = re.split(r'[.;](?:\s|$)|\s+em formato\s+', valor, 1, flags=re.I)[0]
        introducao = (rf'(?:objeto|escopo|serviço)\s*:\s*|[ao]\s+(?:{PAPEL})\s+fará\s+'
                      r'|(?:a\s+)?realizar\s+')
        valor = re.sub(rf'^(?:{introducao})?(?:[oa]\s+)?', '', valor.strip(), flags=re.I)
    return valor


def _sem_acordo(texto, inicio, fim):
    # A vírgula encerra o valor, mas pode introduzir uma ressalva sobre ele.
    antes = re.split(r'[.;,!?]|\b(?:mas|porém|contudo|e)\b', texto[:inicio], flags=re.I)[-1]
    depois = re.split(r'[.;!?]', texto[fim:], 1)[0]
    ressalva = re.sub(r'^\s*,?\s*(?:(?:mas|porém|contudo)\s+)?', '', depois, flags=re.I)
    prazo_fixo = re.fullmatch(
        r'o (?:prazo|vencimento)\s+não admite (?:prorrogação|alteração)', ressalva.strip(), re.I)
    sujeito = re.match(r'(?:o prazo|a proposta|a condição|o vencimento|o pagamento)\s+', ressalva, re.I)
    if sujeito:
        ressalva = ressalva[sujeito.end():]
    aceite = r'\b(?:aceit[ao]|aprovad[ao]|acordad[ao]|pactuad[ao])\b'
    contexto = re.split(r',|\b(?:mas|porém|contudo|e)\b', ressalva, 1, flags=re.I)[0]
    # Com sujeito explícito, não confirmar o prazo diante de uma negativa ambígua.
    if sujeito and not prazo_fixo and re.search(r'\bnão\b', contexto, re.I):
        return True
    if re.match(r'(?:ainda\s+)?não\b', contexto, re.I) and re.search(
            rf'{aceite}|\b(?:aceite|aprovação|acordo|se aplica)\b', contexto, re.I):
        return True
    negativa = r'sem (?:aceite|aprovação|acordo)|pendente|sujeit[ao] a|rejeitad[ao]|recusad[ao]'
    if re.match(rf'(?:(?:ainda|foi|está|será)\s+)*(?:{negativa})\b', ressalva, re.I):
        return True
    if re.search(r'\b(?:não|sem|rejeitou|recusou|descartou)\b', antes, re.I):
        return True
    proposta = re.search(r'\b(?:propost[ao]|sugestão|sugerid[ao]|propõe|sugere)\b', antes, re.I)
    return bool(proposta and not (re.search(aceite, antes, re.I)
                                  or re.match(rf'(?:foi\s+)?{aceite}', ressalva, re.I)))


def _pagamento(valor, locais):
    # Só aceitar prazo regido por pagamento/vencimento, não a data de negociar o prazo.
    if not isinstance(valor, str) or not valor.strip():
        return None, []
    marcador = r'\b(?:pagamentos?|pagável|pagáveis|pag[oa]s?|pagará|pagar|vencem?|vencerá|vencerão|vencimentos?)\b'
    verbo = r'(?:\s+(?:será|é|deverá ser|ocorrerá|feito|efetuado|realizado|devido))*'
    prazo = r'(?:em|até|no|na|após|antes|ao|à|a cada|todo|dia)\s+[^.;,!?]+'
    padrao = re.compile(marcador + verbo + rf'\s*[:–-]?\s+({prazo})', re.I)
    literal = re.compile(r'\s+'.join(map(re.escape, valor.strip().rstrip('.;,!?').split())))
    opcoes = {}
    for e, bloco, inicio in locais:
        for m in padrao.finditer(bloco.trecho):
            trecho = re.split(r'\s+(?:mas|porém|e [oa]s?|(?:ainda\s+)?não)\b', m[1], 1, flags=re.I)[0].strip()
            indefinido = r'\b(?:parcelas?|orçamento|valor|definir|combinar|negociar|(?:definid|negociad|combinad)[ao]s?)\b'
            if re.search(indefinido, trecho, re.I):
                continue
            if re.match(r'em\s+', trecho, re.I) and not re.search(
                    r'\d|\b(?:até|dias?|horas?|semanas?|mês|meses|anos?|prazo)\b', trecho, re.I):
                continue
            fim = m.start(1) + len(trecho)
            if _sem_acordo(bloco.trecho, m.start(), fim):
                continue
            for v in literal.finditer(bloco.trecho):
                # Condição completa na proposta e na citação, admitindo preposição omitida.
                limite = m.start(1) + len(trecho.split()[0]) + 1
                if max(inicio, v.start()) <= limite and min(inicio + len(e.trecho), v.end()) >= fim:
                    opcoes[trecho] = [bloco]
    return next(iter(opcoes.items())) if len(opcoes) == 1 else (None, [])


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
        return _data(chave, valor, evidencia, bloco, inicio)
    if chave == 'periodicidade':
        if valor == 'semanal':
            return re.search(r'\bseman(?:al|ais)\b', trecho, re.I)
        return valor in PERIODOS and re.search(rf'\b(?:{PERIODOS[valor]})\b', trecho, re.I)
    literal = re.search(r'\s+'.join(map(re.escape, valor.split())), evidencia.trecho)
    if literal and chave in ('contratante', 'contratada'):
        return _papel_compativel(chave, bloco, inicio + literal.start())
    return bool(literal)


def _ampliar_preco(valor, fontes, locais):
    if type(valor) is not int or len(fontes) != 1 or len(locais) != 1:
        return []
    evidencia, bloco, inicio = locais[0]
    if bloco != fontes[0]:
        return []
    # Se o mesmo número também tiver outro papel no bloco, o recorte é ambíguo.
    moedas = [m for m in BRL.finditer(bloco.trecho)
              if int(m[1].replace('.', '').replace(',', '')) == valor]
    if len(moedas) == 1 and inicio <= moedas[0].start(1) and (
            moedas[0].end(1) <= inicio + len(evidencia.trecho)):
        return [bloco]
    return []


def _aplicavel(tipo, evidencia, bloco, inicio):
    trecho = evidencia.trecho.lower()
    if not all(re.search(p, trecho) for p in ALERTAS[tipo]):
        return False
    # A citação pode omitir a negação em qualquer das extremidades.
    antes = re.split(r'[.;!?]', bloco.trecho[:inicio])[-1].lower()
    contexto = antes + trecho
    if trecho[-1] not in '.;!?':
        restante = bloco.trecho[inicio + len(evidencia.trecho):]
        contexto += re.split(r'[.;!?]', restante, 1)[0].lower()
    # Uma negação não atravessa o núcleo de outra categoria nem uma adversativa.
    nucleos = {'multa': r'multa|penalidade|moratória',
               'renovacao_automatica': r'renov\w*|prorrog\w*',
               'rescisao_com_aviso': r'aviso|notificaç\w*|comunicaç\w*'}
    alvo = rf'\b(?:{nucleos[tipo]})\b'
    outros = '|'.join(p for k, p in nucleos.items() if k != tipo)
    negativa = r'\b(?:sem|nem|não|nenhum[ao]?|inexiste|dispensa|isenta)\b'
    # A negação de uma lista também rege o segundo termo coordenado.
    lista = rf'\b(?:{outros})\b(?:\s+prévi[ao])?\s+(?:e|ou|nem)\s+'
    if re.search(negativa + r'[^.;!?,]{0,35}' + lista + alvo, contexto):
        return False
    for parte in re.split(rf'\b(?:mas|porém|contudo|{outros})\b', contexto):
        if re.search(negativa + r'[^.;!?]{0,65}' + alvo, parte):
            return False
        if re.search(alvo + r'\s+(?:(?:é|será|foi)\s+)?indevid[ao]\b', parte):
            return False
        if re.search(alvo + r'[^.;!?]{0,40}(?:não\s+(?:se\s+)?(?:aplic|incid|será|é|ocorr|haver|exig)'
                     r'|dispensad|inaplicável)', parte):
            return False
    return True


def _quantidades(documento):
    simples = ('zero uma duas três quatro cinco seis sete oito nove dez onze doze treze '
               'quatorze quinze dezesseis dezessete dezoito dezenove').split()
    numeros = {nome: n for n, nome in enumerate(simples)}
    numeros.update(um=1, dois=2, catorze=14, cem=100, cento=100)
    dezenas = 'vinte trinta quarenta cinquenta sessenta setenta oitenta noventa'.split()
    numeros.update({nome: 10 * n for n, nome in enumerate(dezenas, 2)})
    termo = r'(?:' + '|'.join(numeros) + r'|mil|\w+cent[ao]s|milhão|milhões)'
    padrao = rf'\b(\d+|{termo}(?:\s+e\s+{termo})*)(?:\s*\([\w\s-]+\))?\s+(?:parcelas|mensalidades)\b'
    quantidades = set()
    for bloco in documento:
        for n in re.findall(padrao, bloco.trecho.lower()):
            if n.isdecimal():
                quantidades.add(int(n))
            else:
                partes = re.split(r'\s+e\s+', n)
                if any(p not in numeros for p in partes):
                    return None  # Nunca usar apenas a cauda de um numeral não suportado.
                quantidades.add(sum(numeros[p] for p in partes))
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
        por_trecho = [_localizar(documento, t) for t in candidato.trechos]
        locais = [local for grupo in por_trecho for local in grupo]
        if chave == TOTAL and valor is None and not valores:
            # Só ignorar citações reais exclusivamente de parcelas. Uma invenção
            # ou um preço proposto sem apoio continua sujeito à correção.
            rotulos = [set(ROTULO.findall(t.lower())) for t in candidato.trechos]
            if all(por_trecho) and all(r and r.isdisjoint({'total', 'global'}) for r in rotulos):
                continue
        valor = _recortar(chave, valor)
        if chave == 'pagamento':
            valor, apoio = _pagamento(valor, locais)
        else:
            contexto = chave in ('contratante', 'contratada', 'inicio', 'fim', 'objeto', 'periodicidade') or chave.startswith('cnpj_')
            apoio = [b if contexto else e for e, b, i in locais if _sustenta(chave, valor, e, b, i)]
        if not apoio and chave in PRECOS and valor in valores and len(por_trecho) == 1:
            apoio = _ampliar_preco(valor, fontes, locais)
        if apoio and (chave not in PRECOS or valor in valores):
            if chave == 'periodicidade' and valor == 'semanal':
                valor = 'outra'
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
    if parcela.valor is not None and total.valor is not None:
        motivo = None
        if quantidades is None:
            motivo = 'quantidade de parcelas não interpretada'
        elif len(quantidades) == 1 and parcela.valor * quantidades.pop() != total.valor:
            motivo = 'soma das parcelas difere do total'
        if motivo:
            for chave in PRECOS:
                registrar(chave, motivo, parcela.evidencias + total.evidencias)

    for chave in ('contratante', 'contratada', 'inicio'):
        if campos[chave].situacao == 'ausente':
            registrar(chave, 'informação crítica ausente', [], False)
    if all(campos[k].situacao == 'ausente' for k in PRECOS):
        registrar('documento', 'preço ausente', [], False)

    for tipo in ALERTAS:
        validas, rejeitadas = [], []
        for t in dict.fromkeys(getattr(proposta, tipo)):
            locais = _localizar(documento, t)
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
