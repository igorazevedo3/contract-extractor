"""A API propõe; somente a aplicação atribui referências, situações e estado."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Candidato(Modelo):
    valor: str | int | None
    trechos: list[str]


class CamposPropostos(Modelo):
    contratante: Candidato
    contratada: Candidato
    cnpj_contratante: Candidato
    cnpj_contratada: Candidato
    objeto: Candidato
    inicio: Candidato
    fim: Candidato
    valor_parcela_centavos: Candidato
    valor_total_centavos: Candidato
    periodicidade: Candidato
    pagamento: Candidato


class Proposta(CamposPropostos):
    multa: list[str]
    renovacao_automatica: list[str]
    rescisao_com_aviso: list[str]


class Evidencia(Modelo):
    pagina: int | None
    paragrafo: int
    trecho: str


class Campo(Modelo):
    valor: str | int | None
    situacao: Literal['confirmado', 'ausente', 'pendente']
    evidencias: list[Evidencia]


class Alerta(Modelo):
    tipo: Literal['multa', 'renovacao_automatica', 'rescisao_com_aviso']
    evidencias: list[Evidencia]


class Pendencia(Modelo):
    alvo: str
    motivo: str
    evidencias: list[Evidencia]


class Ficha(Modelo):
    documento_id: str
    campos: dict[str, Campo]
    alertas: list[Alerta]
    pendencias: list[Pendencia]
    estado: Literal['completo', 'revisar']


class Execucao(Modelo):
    primeira_ms: float | None = None
    final_ms: float | None = None
    primeira: Proposta | None = None
    final: Ficha | None = None
    erro: str | None = None
    eventos: list[dict] = []
    custo_usd: float | None = None
