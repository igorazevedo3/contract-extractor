"""Textos e trechos da conversa. Não depende do Streamlit."""

import re
from html import escape
from itertools import groupby

from revisao import ALERTAS, PARCELA, PRECOS, TOTAL
from extrator.precos import BRL, buscar_evidencias
from extrator.validacao import MESES

ROTULOS = {
    'contratante': 'Quem contrata', 'contratada': 'Quem presta',
    'cnpj_contratante': 'CNPJ de quem contrata', 'cnpj_contratada': 'CNPJ de quem presta',
    'objeto': 'Serviço', 'inicio': 'Início', 'fim': 'Fim', PARCELA: 'Parcela', TOTAL: 'Total',
    'periodicidade': 'Frequência do pagamento', 'pagamento': 'Pagamento',
    'multa': 'Multa', 'renovacao_automatica': 'Renovação automática',
    'rescisao_com_aviso': 'Rescisão com aviso prévio', 'documento': 'Preço',
}
PERIODO = {'mensal': 'por mês', 'trimestral': 'por trimestre', 'anual': 'por ano', 'unica': 'pagamento único'}
AUSENTE = 'O contrato não informa'
CARTOES = (
    ('D03', 'Dois preços no mesmo contrato', 'Serviços de rede. Veja como uma dúvida vira decisão.'),
    ('D01', 'Um contrato sem dúvidas', 'Manutenção preventiva, com valores e prazos claros.'),
    ('D06', 'Preço que ainda não existe', 'Produção editorial, com valor a definir depois.'),
    ('D09', 'PDF com três riscos', 'Coleta industrial, com multa e renovação automática.'),
)
PERGUNTAS = {'riscos': 'Quais são os riscos?', 'custo': 'Quanto custa?', 'prazo': 'Até quando vale?',
             'confiar': 'Posso confiar nisso?', 'resumo': 'Ver resumo'}


def nome(alvo):
    return ROTULOS[alvo].lower().replace('cnpj', 'CNPJ')


def numero(n, casas):
    return f'{n:,.{casas}f}'.translate(str.maketrans(',.', '.,'))


def formatar(campo, valor):
    if valor is None:
        return None
    if campo in PRECOS:
        return 'R$ ' + numero(valor / 100, 2)
    if campo.startswith('cnpj_') and len(valor) == 14:
        return f'{valor[:2]}.{valor[2:5]}.{valor[5:8]}/{valor[8:12]}-{valor[12:]}'
    if campo in ('inicio', 'fim'):
        return '/'.join(reversed(valor.split('-')))
    return valor


def opcoes(ficha):
    """Primeiro conflito de preços que a pessoa pode decidir: (campo, valores)."""
    for p in ficha['pendencias']:
        if p['alvo'] in PRECOS:
            papel = PRECOS[p['alvo']]
            valores = dict.fromkeys(e['centavos'] for t in p['evidencias']
                                    for e in buscar_evidencias(t['trecho']).get(papel, []))
            if len(valores) > 1:
                return p['alvo'], [formatar(p['alvo'], v) for v in valores]
    return None, []


def frase_do_valor(contrato, campo, valor):
    """Frase que apoia o valor no papel certo, para mostrar e conferir."""
    for frase in contrato.frases():
        if any(formatar(campo, e['centavos']) == valor
               for e in buscar_evidencias(frase).get(PRECOS[campo], [])):
            return frase
    return ''


def situacao(ficha):
    n = len(ficha['pendencias'])
    if not n:
        return 'Nenhuma dúvida em aberto'
    if opcoes(ficha)[0] and n == 1:
        return '1 decisão para você'
    return f'{n} ponto{"s" * (n > 1)} em aberto'


def destaques(ficha, alvos):
    """Trechos exatos do contrato que mostram cada item."""
    saida = []
    for alvo in alvos:
        if alvo in ALERTAS:
            saida += [e['trecho'] for a in ficha['alertas'] if a['tipo'] == alvo for e in a['evidencias']]
            continue
        c = ficha['campos'][alvo]
        for e in c['evidencias']:
            t, v = e['trecho'], c['valor']
            if alvo in PRECOS:
                aceitos = {v} if v is not None else {
                    x['centavos'] for x in buscar_evidencias(t).get(PRECOS[alvo], [])}
                saida += [m[0] for m in BRL.finditer(t)
                          if int(re.sub(r'\D', '', m[1])) in aceitos]
            elif v is None:
                continue
            elif alvo in ('inicio', 'fim'):
                a, m, d = v.split('-')
                achado = re.search(rf'0?{int(d)}(?:/0?{int(m)}/|\s+de\s+{MESES[int(m) - 1]}\s+de\s+){a}|{v}', t, re.I)
                saida += [achado[0]] if achado else []
            elif alvo.startswith('cnpj_'):
                saida.append(formatar(alvo, v) if formatar(alvo, v) in t else v)
            elif alvo != 'periodicidade':
                saida.append(v)
    return list(dict.fromkeys(saida))


def contrato_html(contrato, trechos, tecnico):
    partes = []
    padroes = [re.compile(r'\s+'.join(map(re.escape, t.split()))) for t in trechos if t.strip()]
    for pagina, grupo in groupby(contrato.documento, key=lambda b: b.pagina):
        blocos = list(grupo)
        # No PDF, uma citação pode atravessar linhas; no texto, fica em um parágrafo.
        texto = '\n'.join(b.trecho for b in blocos)
        marcado = bytearray(len(texto))
        for m in (m for p in padroes for m in p.finditer(texto)):
            marcado[m.start():m.end()] = b'\1' * (m.end() - m.start())
        i = 0
        for b in blocos:
            corpo, fim = '', i + len(b.trecho)
            for sim, g in groupby(range(i, fim), key=marcado.__getitem__):
                g = list(g)
                t = escape(texto[g[0]:g[-1] + 1])
                corpo += (f'<mark style="background:#FBCFA8;color:#14284C;padding:1px 3px;'
                          f'border-radius:3px;font-weight:600">{t}</mark>' if sim else t)
            ref = f'p. {pagina}, linha {b.paragrafo}' if pagina else f'¶ {b.paragrafo}'
            ref = f'<small style="opacity:.7">{ref}</small> ' if tecnico else ''
            partes.append(f'<p style="white-space:pre-line;overflow-wrap:anywhere;margin:0 0 14px">{ref}{corpo}</p>')
            i = fim + 1
    return ''.join(partes)


def fato(ficha, rotulo, campo, valor=None):
    v = formatar(campo, ficha['campos'][campo]['valor'])
    pendente = ficha['campos'][campo]['situacao'] == 'pendente'
    texto = 'Em dúvida' if pendente else (valor or v if v else AUSENTE)
    mostrar = [campo] if destaques(ficha, [campo]) else []
    return {'rotulo': rotulo, 'valor': texto, 'mostrar': mostrar}


def _prazo(ficha):
    inicio, fim = (formatar(k, ficha['campos'][k]['valor']) for k in ('inicio', 'fim'))
    duvida = [nome(k) for k in ('inicio', 'fim') if ficha['campos'][k]['situacao'] == 'pendente']
    if duvida:
        return 'Não consegui confirmar o ' + ' e o '.join(duvida)
    if inicio and fim:
        return f'{inicio} a {fim}'
    if inicio:
        return f'Desde {inicio}, sem data final'
    return f'Até {fim}, sem data de início' if fim else AUSENTE


def decisao(ficha):
    campo, _ = opcoes(ficha)
    preco = 'a parcela' if campo == PARCELA else 'o total'
    return {'de': 'ia', 'decisao': True, 'foco': [campo], 'paras': [
        f'O contrato traz valores diferentes para {preco}. Qual vale? Marquei todos no texto.']}


def abertura(ficha):
    campo, _ = opcoes(ficha)
    n = len(ficha['pendencias'])
    outros = [nome(p['alvo']) for p in ficha['pendencias'] if p['alvo'] != campo]
    if not n:
        paras = ['Pronto. Encontrei as informações principais e nenhuma dúvida para você resolver.']
    elif campo and not outros:
        paras = ['Li o contrato. Quase tudo está claro, mas um ponto precisa de você.']
    elif outros == ['preço']:
        paras = ['Li o contrato. Um ponto fica em aberto: não encontrei nenhum preço. '
                 'Deixei em branco em vez de supor um valor.']
    else:
        paras = [f'Li o contrato. Não consegui confirmar: {", ".join(outros)}. Deixei em aberto em vez de supor.',
                 'Se a resposta estiver no texto, use "Corrigir algo" para indicar a frase.']
    preco = TOTAL if ficha['campos'][TOTAL]['valor'] is not None else PARCELA
    valor = formatar(preco, ficha['campos'][preco]['valor'])
    fatos = [fato(ficha, ROTULOS[k], k) for k in ('contratante', 'contratada', 'objeto')]
    fatos.append({'rotulo': 'Prazo', 'valor': _prazo(ficha),
                  'mostrar': [k for k in ('inicio', 'fim') if ficha['campos'][k]['valor']]})
    fatos.append(fato(ficha, 'Valor', preco, valor and valor + (' no total' if preco == TOTAL else ' por parcela')))
    msgs = [{'de': 'ia', 'paras': paras, 'fatos': fatos, 'foco': []}]
    return msgs + ([decisao(ficha)] if campo else [])


def responder(pergunta, ficha, alteracoes=()):
    campos, achados = ficha['campos'], [a['tipo'] for a in ficha['alertas']]
    duvidas = [p['alvo'] for p in ficha['pendencias']]
    r = {'de': 'ia', 'paras': [], 'foco': []}
    if pergunta == 'riscos':
        incertos = [nome(a) for a in ALERTAS if a in duvidas]
        if achados:
            r['paras'] = ['Encontrei um ponto de atenção:' if len(achados) == 1
                          else f'Encontrei {len(achados)} pontos de atenção:']
        elif not incertos:
            r['paras'] = ['Não encontrei multa, renovação automática nem saída com aviso prévio. '
                          'São os três riscos que eu procuro; pode haver outros.']
        if incertos:
            r['paras'].append(f'Não consegui confirmar: {", ".join(incertos)}. Confira no texto.')
        r['citas'] = [{'rotulo': ROTULOS[a['tipo']], 'texto': e['trecho']}
                      for a in ficha['alertas'] for e in a['evidencias']]
        r['foco'] = achados
    elif pergunta == 'prazo':
        inicio, fim = (formatar(k, campos[k]['valor']) for k in ('inicio', 'fim'))
        if inicio and fim:
            r['paras'] = [f'Vale de {inicio} a {fim}.']
        elif inicio and campos['fim']['situacao'] == 'ausente':
            r['paras'] = [f'Começa em {inicio}. O contrato não informa uma data final.']
        else:
            r['paras'] = [_prazo(ficha) + '.']
        r['paras'].append('Atenção: há renovação automática.' if 'renovacao_automatica' in achados
                          else 'Não consegui confirmar se há renovação automática.' if 'renovacao_automatica' in duvidas
                          else 'Não encontrei renovação automática.')
        r['foco'] = ['inicio', 'fim'] + [a for a in achados if a == 'renovacao_automatica']
    elif pergunta == 'custo':
        campo, valores = opcoes(ficha)
        if campo:
            r['paras'] = [f'Ainda está em dúvida: o contrato traz {" e ".join(valores)}. '
                          'Escolha qual vale em "Decidir o valor".']
            r['foco'] = [campo]
        elif all(campos[k]['situacao'] == 'ausente' for k in PRECOS):
            r['paras'] = ['O contrato não informa preço. Peça o valor por escrito antes de assinar.']
        else:
            parcela = formatar(PARCELA, campos[PARCELA]['valor'])
            periodo = PERIODO.get(campos['periodicidade']['valor'], '')
            r['paras'] = ['Isto é o que encontrei sobre valores:']
            r['fatos'] = [fato(ficha, 'Parcela', PARCELA, parcela and f'{parcela} {periodo}'.strip()),
                          fato(ficha, 'Total', TOTAL), fato(ficha, 'Pagamento', 'pagamento')]
            r['foco'] = [PARCELA, TOTAL, 'pagamento']
    elif pergunta == 'confiar':
        r['paras'] = [
            'Cada resposta aponta para a frase do contrato, e regras fixas conferem CNPJ, datas e valores. '
            'Se algo não se sustenta, eu aviso em vez de completar.',
            'Com cautela. Nos 12 contratos usados para ajustar o sistema, ele acertou 167 de 168 informações. '
            'Em 8 contratos inéditos, acertou 106 de 124 e foi reprovado nos critérios que definimos antes do teste. '
            'Em um deles, com campos em branco, errou o nome das empresas. Trate o resultado como uma '
            'primeira leitura e confira no contrato.']
    else:
        r['paras'] = ['Este é o resumo final.' if not duvidas else
                      'Este é o resumo. Ele sai marcado como "precisa de revisão", porque ainda há ponto em aberto.',
                      'Alterado por você: ' + ', '.join(nome(c) for c in alteracoes) + '.'
                      if alteracoes else 'Você não alterou nenhuma informação.']
        r['fatos'] = resumo(ficha)
        r['resumo'] = True
    return r


def resumo(ficha):
    fatos = [fato(ficha, ROTULOS[k], k) for k in ficha['campos']]
    riscos = [ROTULOS[a['tipo']] for a in ficha['alertas']]
    riscos += [ROTULOS[p['alvo']] + ' (não confirmado)' for p in ficha['pendencias'] if p['alvo'] in ALERTAS]
    return fatos + [{'rotulo': 'Riscos', 'valor': ', '.join(riscos) or 'Nenhum dos três procurados', 'mostrar': []}]


def resumo_txt(titulo, ficha, alteracoes):
    linhas = [f'Resumo do contrato: {titulo}',
              'Situação: ' + ('precisa de revisão' if ficha['pendencias'] else 'sem dúvidas em aberto'), '']
    linhas += [f'{f["rotulo"]}: {f["valor"]}' for f in resumo(ficha)]
    for a in ficha['alertas']:
        linhas += [f'  {ROTULOS[a["tipo"]]}: "{e["trecho"]}"' for e in a['evidencias']]
    if alteracoes:
        linhas += ['', 'Alterado por uma pessoa: ' + ', '.join(ROTULOS[c] for c in alteracoes)]
    return '\n'.join(linhas + ['', 'Leitura feita por IA. Não é parecer jurídico.', ''])


def regras(ficha, alteracoes):
    """O que cada checagem em código concluiu, para o modo técnico."""
    def linha(regra, chaves, texto):
        cs = [ficha['campos'][k] for k in chaves]
        motivos = list(dict.fromkeys(p['motivo'] for p in ficha['pendencias'] if p['alvo'] in chaves))
        resultado = ('Em dúvida: ' + '; '.join(motivos) if motivos
                     else 'Decidido por você' if any(k in alteracoes for k in chaves)
                     else 'Passou' if any(c['situacao'] == 'confirmado' for c in cs) else 'Sem informação')
        return regra, resultado, texto

    n = len(ficha['alertas'])
    incertos = any(p['alvo'] in ALERTAS for p in ficha['pendencias'])
    return [
        linha('Partes', ['contratante', 'contratada'], 'O nome está escrito no trecho e ligado ao papel certo. '
              'Termos genéricos, como "a contratada", são recusados.'),
        linha('CNPJ', ['cnpj_contratante', 'cnpj_contratada'],
              'Dígitos verificadores corretos e número ligado à parte certa.'),
        linha('Serviço', ['objeto'], 'O texto precisa estar escrito no contrato. A regra não confere se ele '
              'descreve mesmo o serviço.'),
        linha('Datas', ['inicio', 'fim'], 'Data escrita com papel de início ou fim. O início não pode vir depois do fim.'),
        linha('Preços', list(PRECOS), 'Valor escrito com papel de parcela ou total. Valores diferentes viram '
              'dúvida, e a soma das parcelas precisa bater com o total.'),
        linha('Pagamento', ['periodicidade', 'pagamento'], 'Só vale condição já combinada. "A definir" não conta.'),
        ('Riscos', 'Em dúvida' if incertos else f'{n} encontrado{"s" * (n > 1)}' if n else 'Nenhum',
         'Só cláusula afirmativa. "Não haverá multa" não gera alerta.'),
    ]


def erro_leitura(execucao):
    if not execucao.eventos:
        return ('Não consegui ler este contrato. O arquivo pode ser uma imagem escaneada ou estar danificado. '
                'Cole o texto ou envie outro arquivo. Nada foi cobrado.')
    falhas = len(execucao.eventos[-1].get('falhas', []))
    if falhas:
        ultima = execucao.eventos[-1]['falhas'][-1]
        if ultima.get('status') == 401:
            return 'A OpenAI recusou a chave. Confira se ela está inteira e ainda vale.'
        if ultima.get('status') in (403, 404):
            return 'Essa chave não tem permissão para usar o modelo do extrator.'
        if ultima.get('codigo') == 'insufficient_quota':
            return 'A conta dessa chave está sem crédito na OpenAI.'
        vezes = {1: 'na primeira tentativa', 2: 'mesmo após duas tentativas'}.get(falhas, 'mesmo após três tentativas')
        return (f'A OpenAI não respondeu, {vezes}. Confira a chave e a conexão e tente de novo. '
                f'Pode ter havido cobrança. Detalhe: {execucao.erro}')
    custo = ('Custo desconhecido; pode ter havido cobrança.' if execucao.custo_usd is None
             else f'Custo: US$ {numero(execucao.custo_usd, 4)}.')
    return f'A leitura não terminou. {execucao.erro} {custo}'
