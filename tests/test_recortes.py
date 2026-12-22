import pytest

from extrator.documento import ler
from extrator.schema import CamposPropostos, Proposta
from extrator.validacao import validar


def campo(texto, chave, valor, trecho=None):
    dados = {k: dict(valor=None, trechos=[]) for k in CamposPropostos.model_fields}
    dados[chave] = dict(valor=valor, trechos=[trecho or valor])
    p = Proposta(**dados, multa=[], renovacao_automatica=[], rescisao_com_aviso=[])
    return validar(ler(texto), p, 'teste')[0].campos[chave]


@pytest.mark.parametrize('texto,esperado', [
    ('A fatura vencerá no dia 17.', 'no dia 17'),
    ('O pagamento será efetuado em até oito dias após entrega.', 'em até oito dias após entrega'),
    ('Extras a orçar, mas o saldo será pago até sexta-feira.', 'até sexta-feira'),
    ('Vencimento: em 4 dias; o restante será negociado.', 'em 4 dias'),
    ('O serviço será orçado em 4 dias.', None),
    ('O calendário de pagamento será definido após vistoria.', None),
    ('Honorários a combinar antes da entrega.', None),
    ('Pagamento em data a definir após entrega.', None),
    ('Pagamento em reunião futura será definido.', None),
    ('Pagamento em dinheiro.', None),
    ('O pagamento será feito até terça e o calendário adicional será definido depois.', 'até terça'),
    ('Vencimento em 16/08/2032.', 'em 16/08/2032'),
    ('A parcela vence em 3 dias, mas o frete será orçado.', 'em 3 dias'),
    ('Pagamento à vista.', 'à vista'),
    ('O pagamento ocorrerá na data do aceite.', 'na data do aceite'),
    ('O prazo de pagamento em 10 dias ainda será negociado.', None),
    ('Pagamento no valor de 500 reais.', None),
    ('A mensalidade será paga no dia 6 e os extras serão orçados.', 'no dia 6'),
])
def test_condicao(texto, esperado):
    c = campo(texto, 'pagamento', texto)
    assert c.valor == esperado
    if esperado:
        assert c.evidencias == ler(texto)


def test_prazo_curto_precisa_de_contexto():
    prazo = 'em 12 dias'
    assert campo('O pagamento será definido em 12 dias.', 'pagamento', prazo).valor is None
    texto = 'A parcela será paga em 12 dias.'
    assert campo(texto, 'pagamento', prazo).evidencias == ler(texto)
    assert campo(texto, 'pagamento', texto, texto[:-1]).valor == prazo
    assert campo(texto, 'pagamento', 'dias').valor is None


@pytest.mark.parametrize('texto', [
    'Proposta de pagamento em 10 dias, ainda não aceita.',
    'Pagamento em 10 dias, sem aprovação das partes.',
    'Pagamento em 10 dias, ainda não aprovado pelas partes.',
    'Pagamento em 10 dias, mas o prazo não foi aceito.',
    'Pagamento em 10 dias, mas o prazo não obteve aprovação.',
    'Pagamento em 10 dias, ainda não houve consenso para o aceite.',
    'Pagamento em 10 dias, porém a condição não prevaleceu.',
    'Não foi acordado o pagamento em 10 dias.',
    'O vencimento em 10 dias não se aplica.',
    'Pagamento em 10 dias, mas o prazo foi rejeitado.',
    'Pagamento em 10 dias, mas a proposta não admite alteração.',
    'Pagamento em 10 dias, mas a proposta não admite alteração e ainda não foi aceita.',
    'Pagamento em 10 dias, mas o prazo não admite prorrogação e não foi aceito.',
    'Pagamento em 10 dias, mas o vencimento não admite alteração e não foi aprovado.',
    'Foi sugerido o pagamento em 10 dias.',
])
def test_prazo_sem_acordo_mesmo_com_citacao_curta(texto):
    assert campo(texto, 'pagamento', 'em 10 dias').valor is None
    assert campo(texto, 'pagamento', texto).valor is None


@pytest.mark.parametrize('texto', [
    'Proposta de pagamento em 10 dias, ainda não aceita, mas o saldo vence em 5 dias.',
    'Pagamento em 5 dias, mas o frete ainda não foi aprovado.',
    'Pagamento em 5 dias, mas o frete não obteve aprovação.',
    'Pagamento em 5 dias, não se admitindo prorrogação.',
    'Pagamento em 5 dias, mas o prazo não admite prorrogação.',
    'Pagamento em 5 dias, mas o prazo não admite alteração.',
    'Pagamento em 5 dias, mas o vencimento não admite alteração.',
    'Pagamento em 5 dias, não haverá desconto por antecipação.',
    'A proposta de pagamento em 5 dias, aceita por ambas as partes.',
    'Não houve acordo sobre extras, a fatura vence em 5 dias.',
])
def test_acordo_local(texto):
    assert campo(texto, 'pagamento', texto).valor == 'em 5 dias'


def test_data_final_com_contexto_de_vigencia():
    texto = 'Vigência com término em 04/06/2030.'
    assert campo(texto, 'inicio', '2030-06-04', texto).valor is None
    assert campo(texto, 'fim', '2030-06-04', texto).valor == '2030-06-04'


@pytest.mark.parametrize('nome', ['O CONTRATADO', 'Administração', 'prestadora', 'A Contratante'])
def test_sem_nome(nome):
    assert campo(nome + ' deve notificar.', 'contratante', nome).valor is None


@pytest.mark.parametrize('nome', [
    'A parte contratante', 'PARTE CONTRATADA', 'A empresa prestadora de serviços',
    'O tomador de serviços', 'Administração Pública Contratante',
])
def test_papel_composto_sem_nome(nome):
    assert campo(nome + ' deverá notificar.', 'contratante', nome).valor is None


@pytest.mark.parametrize('nome', ['Cliente Azul Ltda.', 'Prestadora Norte S.A.', 'Parte Contratante Ltda.'])
def test_nome_empresarial_com_prefixo_de_papel(nome):
    texto = 'Contratada: ' + nome
    assert campo(texto, 'contratada', nome).valor == nome
    assert campo(texto, 'contratada', texto).valor == nome


def test_partes_e_identificadores():
    texto = 'Contratante: Coral Ltda., CNPJ 99.783.001/0001-17; Contratado: Nilo ME.'
    assert campo(texto, 'contratante', 'Contratante: Coral Ltda.').valor == 'Coral Ltda.'
    assert campo(texto, 'contratada', 'Nilo ME').evidencias == ler(texto)
    assert campo(texto, 'contratante', 'Nilo ME').valor is None
    args = ('99783001000117', '99.783.001/0001-17')
    assert campo(texto, 'cnpj_contratante', *args).evidencias == ler(texto)
    assert campo(texto, 'cnpj_contratada', *args).valor is None


def test_nome_com_papel_sem_dois_pontos():
    texto = 'A contratada Cedro Ltda. realizará os serviços.'
    assert campo(texto, 'contratada', 'A contratada Cedro Ltda.').valor == 'Cedro Ltda.'
    assert campo(texto, 'contratante', 'A contratada Cedro Ltda.').valor is None


def test_intervalo():
    texto = 'Assinatura: 01/01/2029. Vigência de 02/01/2029 a 03/01/2029.'
    for dia, chave in [(2, 'inicio'), (3, 'fim')]:
        args = (f'2029-01-0{dia}', f'0{dia}/01/2029')
        assert campo(texto, chave, *args).evidencias == ler(texto)
        assert campo(texto, 'inicio' if dia == 3 else 'fim', *args).valor is None
    assert campo(texto, 'inicio', '2029-01-01', '01/01/2029').valor is None


def test_escopo():
    texto = 'Escopo: produção de mapas em formato digital. A equipe manterá cópias.'
    assert campo(texto, 'objeto', texto).valor == 'produção de mapas'
