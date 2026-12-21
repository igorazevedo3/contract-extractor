"""Parágrafos numerados por página e localização literal sem normalizar a saída."""

import re
from io import BytesIO

from pypdf import PdfReader

from .schema import Evidencia


def ler(entrada: str | bytes) -> list[Evidencia]:
    if isinstance(entrada, str):
        paginas = [(None, entrada)]
    else:
        try:
            pdf = PdfReader(BytesIO(entrada), strict=True)
            paginas = [(n, p.extract_text()) for n, p in enumerate(pdf.pages, 1)]
        except Exception as erro:  # pypdf pode propagar erros internos do decodificador.
            raise ValueError('PDF ilegível.') from erro
    if not paginas or any(not t.strip() or '\x00' in t for _, t in paginas):
        raise ValueError('Entrada vazia ou página sem texto.')
    resultado = []
    for pagina, texto in paginas:
        # PDF não tem parágrafos lógicos: usar linhas extraídas como blocos físicos.
        separador = r'\n\s*\n' if pagina is None else r'\n+'
        for n, bloco in enumerate(re.split(separador, texto.strip()), 1):
            resultado.append(Evidencia(pagina=pagina, paragrafo=n, trecho=bloco.strip()))
    return resultado


def localizar(documento, trecho):
    if not trecho.strip():
        return
    padrao = re.compile(r'\s+'.join(map(re.escape, trecho.split())))
    for bloco in documento:
        for m in padrao.finditer(bloco.trecho):
            yield bloco.model_copy(update={'trecho': m.group()}), bloco, m.start()
