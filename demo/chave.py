"""A chave da OpenAI de quem visita a demo pública. Vale para uma leitura e não é gravada.

O extrator está congelado por hash e cria sozinho o cliente da OpenAI. Por isso a chave entra por fora: este módulo
carrega uma cópia só sua do pipeline e troca, nela, o nome `OpenAI` por `_cliente`. O arquivo não muda, e o pipeline
do resto do projeto continua como era.
"""

import re
from contextvars import ContextVar
from importlib.util import find_spec, module_from_spec

from openai import OpenAI

from revisao import ler

FORMATO = re.compile(r'sk-[A-Za-z0-9_-]{16,300}')
MAXIMO_DE_LETRAS = 100_000
# Cada visitante roda em uma thread, e cada thread enxerga só a própria chave.
_chave = ContextVar('chave', default=None)


def _cliente(**opcoes):
    if (chave := _chave.get()) is None:
        raise RuntimeError('Leitura sem a chave do visitante.')  # Nunca cair na chave do ambiente.
    return OpenAI(api_key=chave, **opcoes)


_origem = find_spec('extrator.pipeline')
_pipeline = module_from_spec(_origem)
_origem.loader.exec_module(_pipeline)
_pipeline.OpenAI = _cliente


def problema(chave):
    """O que impede de usar a chave, ou None."""
    if not chave:
        return 'Falta a sua chave da OpenAI. Nada foi enviado.'
    if not FORMATO.fullmatch(chave):
        return 'Essa chave não parece ser da OpenAI. Ela começa com sk-. Confira se copiou inteira. Nada foi enviado.'
    return None


def longo(entrada):
    """O pipeline manda o contrato inteiro até três vezes, e quem paga é o visitante."""
    try:
        return sum(len(b.trecho) for b in ler(entrada)) > MAXIMO_DE_LETRAS
    except ValueError:
        return False  # O pipeline explica o arquivo ilegível.


def extrair(entrada, chave):
    """Lê com a chave do visitante. Sem uma chave válida, para: nunca usa a do ambiente."""
    if erro := problema(chave):
        raise ValueError(erro)
    antes = _chave.set(chave)
    try:
        return _pipeline.extrair(entrada, 'few-shot')
    finally:
        _chave.reset(antes)
