"""Checagem conservadora para preços em BRL precedidos pelo papel do valor."""

import re

from pydantic import BaseModel, ConfigDict


class Preco(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    centavos: int
    trecho: str


class Proposta(BaseModel):
    model_config = ConfigDict(extra='forbid')
    parcela: Preco | None
    total: Preco | None


ROTULO = re.compile(r'\b(total|global|parcelas?|mensalidades?|mensal|mensais)\b', re.I)
BRL = re.compile(r'R\$\s*([0-9]+(?:\.[0-9]{3})*,[0-9]{2})(?!\d)')


def buscar_evidencias(texto, campo='ambos'):
    encontrados = {}
    for numero, paragrafo in enumerate(re.split(r'\n\s*\n', texto.strip()), 1):
        inicio = 0
        for moeda in BRL.finditer(paragrafo):
            # Usar o último rótulo antes deste preço, nunca o do preço anterior.
            contexto = paragrafo[inicio:moeda.start()]
            inicio = moeda.end()
            rotulos = ROTULO.findall(re.split(r'[.;!?]', contexto)[-1])
            if not rotulos:
                continue
            alvo = 'total' if rotulos[-1].lower() in ('total', 'global') else 'parcela'
            if campo in ('ambos', alvo):
                valor = int(moeda[1].replace('.', '').replace(',', ''))
                encontrados.setdefault(alvo, []).append({
                    'centavos': valor, 'paragrafo': numero, 'trecho': paragrafo,
                })
    return encontrados


def validar(texto, proposta):
    candidatos = buscar_evidencias(texto)
    final, pendencias, divergencias = {}, [], []
    for alvo, preco in proposta:
        evidencias = candidatos.get(alvo, [])
        valores = {e['centavos'] for e in evidencias}
        final[alvo] = None
        if len(valores) > 1:
            motivo = 'conflito entre preços explícitos'
        elif preco is None and not valores:
            continue
        elif (preco and preco.centavos in valores and preco.trecho in texto
              and any(e['centavos'] == preco.centavos for e in
                      buscar_evidencias(preco.trecho, alvo).get(alvo, []))):
            final[alvo] = preco.model_dump()
            continue
        else:
            motivo = 'valor ou trecho não sustentado pelo contrato'
        pendencias.append({'alvo': alvo, 'motivo': motivo, 'evidencias': evidencias})
        if preco is not None or len(valores) == 1:
            divergencias.append(alvo)
    if not candidatos and not pendencias:
        pendencias.append({'alvo': 'preço', 'motivo': 'não localizado', 'evidencias': []})
    return final, pendencias, divergencias
