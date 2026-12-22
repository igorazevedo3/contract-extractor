import json
from pathlib import Path

from .schema import Proposta


TECNICAS = ('zero-shot', 'few-shot', 'cot')
TIPOS = ('multa', 'renovacao_automatica', 'rescisao_com_aviso')
EXEMPLOS = Path(__file__).resolve().parents[1] / 'evals/exemplos'


def _exemplo(caso, arquivos):
    texto = arquivos[f'{caso}.txt'].decode('utf-8')
    g = json.loads(arquivos[f'{caso}.json'])
    proposta = Proposta(**{
        k: {'valor': v, 'trechos': g['evidencias'].get(k, [])}
        for k, v in g['campos'].items()
    }, **{k: g['alertas'].get(k, []) for k in TIPOS})
    return f'\n\nExemplo de entrada:\n{texto}\nSaída:\n{proposta.model_dump_json()}'


def instrucao(base, tecnica, arquivos=None):
    if tecnica == 'few-shot':
        if arquivos is None:
            arquivos = {nome: (EXEMPLOS / nome).read_bytes()
                        for nome in ('E01.txt', 'E01.json', 'E02.txt', 'E02.json')}
        return base + _exemplo('E01', arquivos) + _exemplo('E02', arquivos)
    if tecnica == 'cot':
        return base + ('\nConfira internamente por etapas: identifique os candidatos, '
                       'verifique papéis, conflitos e negações e confira cada campo e alerta '
                       'contra os trechos. Retorne só a ficha, sem expor o raciocínio.')
    return base
