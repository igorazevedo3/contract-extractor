"""Contratos da demo e revisão humana, decidida pelas regras do extrator."""

import json
import re
import sys
from copy import deepcopy
from dataclasses import dataclass, field
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from extrator.documento import ler, localizar  # noqa: E402
from extrator.schema import CamposPropostos, Ficha, Proposta  # noqa: E402
from extrator.validacao import MESES, PARCELA, PRECOS, TOTAL, _quantidades, validar  # noqa: E402

GRAVACAO = RAIZ / 'evals/resultados/dev-03b3.json'
SHA_GRAVACAO = '055ca5eca34a6ee775ad55dbb86542740a567d633130eb755add8bbc267f3384'
CASOS = ('D03', 'D01', 'D06', 'D09')
ALERTAS = ('multa', 'renovacao_automatica', 'rescisao_com_aviso')


@dataclass
class Contrato:
    nome: str
    entrada: str | bytes
    documento: list
    ficha: dict
    execucao: dict = field(default_factory=dict)
    caso: str | None = None

    @classmethod
    def novo(cls, nome, entrada, ficha, execucao=None, caso=None):
        return cls(nome, entrada, ler(entrada), ficha.model_dump(), execucao or {}, caso)

    def frases(self):
        """Frases do contrato para a pessoa escolher, sempre localizáveis no original."""
        saida = []
        for bloco in self.documento:
            for linha in bloco.trecho.split('\n'):
                # No PDF, uma linha iniciada em minúscula continua a anterior.
                if bloco.pagina and saida and saida[-1][0] == bloco.pagina and linha[:1].islower():
                    saida[-1] = (bloco.pagina, saida[-1][1] + ' ' + linha)
                else:
                    saida.append((bloco.pagina, linha))
        partes = (p for _, t in saida for p in re.split(r'(?<=[a-zà-ú0-9)]\.)\s+(?=[A-ZÀ-Ú])', t))
        return list(dict.fromkeys(' '.join(p.split()) for p in partes if len(p.strip()) > 12))


@lru_cache(maxsize=1)
def campanha():
    dados = GRAVACAO.read_bytes()
    if sha256(dados).hexdigest() != SHA_GRAVACAO:
        raise ValueError('Gravação alterada.')
    return json.loads(dados)


def entrada(caso):
    pasta = RAIZ / 'evals/dev'
    if caso == 'D09':
        return (pasta / 'D09.pdf').read_bytes()
    return (pasta / f'{caso}.txt').read_text('utf-8-sig')


def carregar(caso, nome=''):
    if caso not in CASOS:
        raise ValueError('Caso fora da demo.')
    x = next(x['execucao'] for x in campanha()['execucoes']
             if (x['caso'], x['tecnica'], x['repeticao']) == (caso, 'few-shot', 1))
    dados = entrada(caso)
    ficha = Ficha.model_validate(x['final'])
    if sha256(dados if isinstance(dados, bytes) else dados.encode()).hexdigest() != ficha.documento_id:
        raise ValueError('Contrato diferente do que foi lido na gravação.')
    return Contrato.novo(nome or caso, dados, ficha, x, caso)


def comparacao(caso):
    """Média das duas repetições gravadas de cada técnica."""
    linhas = []
    for tecnica, nome in (('zero-shot', 'Zero-shot'), ('few-shot', 'Few-shot'), ('cot', 'CoT')):
        xs = [x for x in campanha()['execucoes'] if (x['caso'], x['tecnica']) == (caso, tecnica)]
        campos = [c for x in xs for c in x['medicao']['final']['campos'].values()]
        linhas.append({
            'tecnica': nome, 'acertos': sum(c['acerto'] for c in campos),
            'esperados': sum(c['esperado'] for c in campos),
            'custo_usd': sum(x['execucao']['custo_usd'] for x in xs) / len(xs),
            'segundos': sum(x['execucao']['final_ms'] for x in xs) / len(xs) / 1000,
        })
    return linhas


def localizados(contrato, frase):
    return list(localizar(contrato.documento, frase))


def interpretar(campo, texto):
    """Converte o que a pessoa escreveu para o tipo canônico, ou None."""
    texto = ' '.join(texto.split())
    if campo in PRECOS:
        m = re.fullmatch(r'(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?', texto)
        return int(m[1].replace('.', '') + (m[2] or '00')) if m else None
    if campo in ('inicio', 'fim'):
        m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', texto)
        if m:
            return f'{m[3]}-{int(m[2]):02}-{int(m[1]):02}'
        m = re.fullmatch(r'(\d{1,2})º? de (\w+) de (\d{4})', texto.lower())
        return f'{m[3]}-{MESES.index(m[2]) + 1:02}-{int(m[1]):02}' if m and m[2] in MESES else None
    if campo.startswith('cnpj_'):
        return re.sub(r'[\s./-]', '', texto).upper() or None
    if campo == 'periodicidade':
        return {'única': 'unica', 'pagamento único': 'unica'}.get(texto.lower(), texto.lower()) or None
    return texto or None


class Revisao:
    def __init__(self, contrato):
        self.contrato = contrato
        self.desfazer()

    def desfazer(self):
        self.ficha = deepcopy(self.contrato.ficha)
        self.alteracoes = {}

    def corrigir(self, campo, texto, frase):
        """Aplica a correção e devolve None, ou devolve o motivo da recusa."""
        if not frase:
            return 'Escolha a frase do contrato que mostra o valor certo.'
        if not texto.strip():
            return 'Escreva o valor certo, como aparece na frase.'
        locais = localizados(self.contrato, frase)
        if not locais:
            return 'Essa frase não está no contrato. Escolha uma da lista.'
        valor = interpretar(campo, texto)
        if valor is None:
            return ('Escreva o valor em reais, como R$ 1.234,00.' if campo in PRECOS
                    else 'Escreva a data completa, como 01/07/2026.')
        novo = None
        for _, bloco, _ in locais:
            # Só o parágrafo citado: o conflito com o resto é o que a pessoa está decidindo.
            vazia = {c: {'valor': None, 'trechos': []} for c in CamposPropostos.model_fields}
            proposta = Proposta.model_validate(
                vazia | {a: [] for a in ALERTAS} | {campo: {'valor': valor, 'trechos': [frase]}})
            ficha, _ = validar([bloco], proposta, self.ficha['documento_id'])
            if ficha.campos[campo].situacao == 'confirmado':
                novo = ficha.campos[campo].model_dump()
                break
        if novo is None:
            return 'Essa frase não confirma esse valor para este item. Escolha outra frase ou ajuste o valor.'

        campos = self.ficha['campos'] | {campo: novo}
        inicio, fim = campos['inicio']['valor'], campos['fim']['valor']
        if inicio and fim and inicio > fim:
            return 'Com essa data, o início ficaria depois do fim.'
        parcela, total = campos[PARCELA]['valor'], campos[TOTAL]['valor']
        if campo in PRECOS and parcela is not None and total is not None:
            n = _quantidades(self.contrato.documento)
            if n is None or len(n) == 1 and parcela * next(iter(n)) != total:
                return 'Com esse valor, a soma das parcelas não bate com o total.'

        anterior = self.alteracoes.get(campo, {}).get(
            'valor_anterior', self.contrato.ficha['campos'][campo]['valor'])
        self.alteracoes[campo] = {'campo': campo, 'valor_anterior': anterior,
                                  'valor': novo['valor'], 'trecho': frase}
        resolvidos = {campo} | ({'documento'} if campo in PRECOS else set())
        pendencias = [p for p in self.ficha['pendencias'] if p['alvo'] not in resolvidos]
        self.ficha = self.ficha | {'campos': campos, 'pendencias': pendencias,
                                   'estado': 'revisar' if pendencias else 'completo'}
        return None

    def exportar(self):
        return json.dumps({'ficha': self.ficha, 'alteracoes_humanas': list(self.alteracoes.values())},
                          ensure_ascii=False, indent=2)
