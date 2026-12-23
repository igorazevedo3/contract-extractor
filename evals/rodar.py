"""Campanha serial em D e reconstrução offline do resumo."""

import fcntl
import json
import os
import sys
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile
from types import MappingProxyType

from extrator.documento import ler
from extrator.pipeline import EXTRACAO, FERRAMENTA, INSTRUCOES, extrair_preparado
from extrator.prompts import TECNICAS, instrucao
from extrator.risco import ESPERAS, MODELO
from extrator.schema import Execucao, Proposta

from .metricas import TARIFA, medir, resumir


RAIZ = Path(__file__).resolve().parent
PUBLICADO = RAIZ / 'resultados/dev.json'
DESTINO = PUBLICADO
SHA_ORIGINAL = 'b637ac1b4589d41ddf4fbf5e03d2fd57c0862fe4ab46a68398635d438597e9b3'
# Lotes encerrados da 03B: aqui entra só o gasto. Para recalcular, usar o commit
# de cada um: c027786 (interrompido em D06) e 34b4042 (completo, sem candidato).
ANTERIORES = {
    'dev-03b.json': 'ef405145f27baa1f13d78e04a148a5d3841758be22934ebdd05a261a3ddbfbf1',
    'dev-03b2.json': '92db6f423bbc2cd8b4cf4659aac461afd3b914285cce4e376a673a2b733926a2',
}
MANIFESTO = 'b829f1edffa22eb8b8ba269d8d401150cb44cdfa3c98131dedd04fbe61ba6628'
SEMENTE = 20260317
LIMITE = 1.0
LIMITE_03B = 1.5  # Acumulado de todas as campanhas, aprovado por Igor em 23/12/2026.
RESERVA = .01  # Por tentativa sem custo informado. Entra na pausa, não na métrica.


def matriz():
    casos = [f'D{i:02}' for i in range(1, 13)]
    Random(SEMENTE).shuffle(casos)
    for rep in (1, 2):
        for i, caso in enumerate(casos):
            for j in range(3):
                tecnica = TECNICAS[(i + j + rep - 1) % 3]
                yield dict(caso=caso, repeticao=rep, tecnica=tecnica)


def _conferir(path, esperado):
    if path.is_symlink():
        raise ValueError('Link inesperado')
    dados = path.read_bytes()
    if sha256(dados).hexdigest() != esperado:
        raise ValueError(f'Hash divergente: {path.name}')
    return dados


def preparar():
    manifesto = json.loads(_conferir(RAIZ / 'manifesto.json', MANIFESTO))
    arquivos = {}
    for grupo in ('dev', 'exemplos'):
        pasta = RAIZ / grupo
        if pasta.is_symlink() or {p.name for p in pasta.iterdir()} != set(manifesto[grupo]):
            raise ValueError('Conjunto local divergente')
        for nome, digest in manifesto[grupo].items():
            arquivos[nome] = _conferir(pasta / nome, digest)
    casos = {}
    for i in range(1, 13):
        caso = f'D{i:02}'
        entrada = arquivos['D09.pdf'] if i == 9 else arquivos[caso + '.txt'].decode('utf-8-sig')
        casos[caso] = entrada, json.loads(arquivos[caso + '.json']), ler(entrada)

    fontes = ['extrator/' + n + '.py' for n in ('pipeline', 'prompts', 'schema', 'documento',
                                                'risco', 'validacao', 'precos')]
    fontes += ['evals/rodar.py', 'evals/metricas.py', 'uv.lock']
    hashes = {n: sha256((RAIZ.parent / n).read_bytes()).hexdigest() for n in fontes}
    prompts = MappingProxyType({**{t: instrucao(EXTRACAO, t, arquivos) for t in TECNICAS},
                                'correcao': INSTRUCOES})
    config = dict(manifesto_sha256=MANIFESTO, arquivos={g: manifesto[g] for g in ('dev', 'exemplos')},
                  modelo=MODELO, effort='none', store=False, max_retries=0, max_correcoes=1,
                  ferramenta=FERRAMENTA, schema=Proposta.model_json_schema(), semente=SEMENTE,
                  tarifa_usd_milhao=TARIFA, limite_usd=LIMITE, fontes_sha256=hashes,
                  prompts_sha256={k: sha256(v.encode()).hexdigest() for k, v in prompts.items()},
                  atribuicao={k: {c: g[c] for c in ('fonte', 'permissao')}
                              for k, (_, g, _) in casos.items() if g['origem'] == 'publico'})
    return config, casos, prompts


def _destino(config):
    return DESTINO.with_name('dev-03b3.json') if 'original_sha256' in config else DESTINO


def _digest(a):
    return sha256(json.dumps(a, sort_keys=True, allow_nan=False).encode()).hexdigest()


def salvar(artefato, diretorio):
    destino = _destino(artefato['config'])
    protegidos = [PUBLICADO, *map(PUBLICADO.with_name, ANTERIORES)]
    if destino.is_symlink() or destino.resolve() in [p.resolve() for p in protegidos]:
        raise ValueError('Destino protegido')
    if destino != DESTINO:
        artefato = dict(artefato, sha256=_digest(artefato))
    with NamedTemporaryFile(dir=destino.parent, delete=False) as tmp:
        tmp.write(json.dumps(artefato, ensure_ascii=False, allow_nan=False).encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, destino)
    os.fsync(diretorio)


def registrar(chave, r, casos):
    _, g, documento = casos[chave['caso']]
    return dict(**chave, execucao=r, medicao=medir(g, documento, r))


def carregar(config, casos, ordem, *, somente_leitura=False):
    destino = _destino(config)
    if destino.is_symlink():
        raise ValueError('Link inesperado')
    a = json.loads(destino.read_bytes())
    if destino != DESTINO and a.pop('sha256', None) != _digest(a):
        raise ValueError('Progresso alterado')
    return _recalcular(a, config, casos, ordem, somente_leitura)


def _recalcular(a, config, casos, ordem, somente_leitura=False):
    if a['config'] != config or a['em_curso'] is not None:
        raise ValueError('Configuração incompatível ou gasto pendente de conciliação')
    linhas = a['execucoes']
    if len(linhas) > len(ordem):
        raise ValueError('Matriz inválida')
    for i, linha in enumerate(linhas):
        chave = ordem[i]
        if any(linha[k] != v for k, v in chave.items()):
            raise ValueError('Ordem incompatível')
        r = Execucao.model_validate(linha['execucao']).model_dump()
        linhas[i] = registrar(chave, r, casos)
    recalculado = resumir(linhas)
    if not somente_leitura and a['resumo'] != recalculado:
        raise ValueError('Progresso ou gasto inconsistente')
    a['resumo'] = recalculado
    return a


def _original(config, casos, ordem):
    a = json.loads(_conferir(DESTINO, SHA_ORIGINAL))
    # Só os componentes revisados podem diferir da versão autenticada pelo hash.
    anterior = a['config']
    fontes = config['fontes_sha256'].copy()
    for nome in ('extrator/pipeline.py', 'extrator/validacao.py', 'extrator/risco.py', 'evals/rodar.py'):
        fontes[nome] = anterior['fontes_sha256'][nome]
    prompts = dict(anterior['prompts_sha256'], correcao=config['prompts_sha256']['correcao'])
    esperado = dict(config, fontes_sha256=fontes, prompts_sha256=prompts)
    a = _recalcular(a, esperado, casos, ordem)
    if len(a['execucoes']) != 72:
        raise ValueError('Original incompleto')
    return a


def _somar(anterior, atual):
    if anterior is None or atual is None:
        return None
    return round(anterior + atual, 9)


def _reserva(linhas):
    return round(RESERVA * sum(len(e.get('falhas', [])) for l in linhas
                               for e in l['execucao']['eventos']), 9)


def _config_nova(config, original):
    lotes = [json.loads(_conferir(PUBLICADO.with_name(n), h)) for n, h in ANTERIORES.items()]
    # O lote de D06 é anterior ao registro de falhas: a busca sem custo entra como reserva.
    custos = [e['custo_usd'] for a in lotes for l in a['execucoes'] for e in l['execucao']['eventos']]
    gasto = sum(RESERVA if c is None else c for c in custos) + _reserva(lotes[-1]['execucoes'])
    return dict(config, original_sha256=SHA_ORIGINAL, anteriores_sha256=ANTERIORES, limite_usd=LIMITE_03B,
                gasto_anterior_usd=_somar(original['resumo']['gasto_usd'], gasto),
                tentativas=dict(maximo=len(ESPERAS) + 1, esperas_s=list(ESPERAS), reserva_usd=RESERVA))


def executar(diretorio, config, casos, ordem, prompts, *, pareada=False):
    if 'gasto_anterior_usd' in config or 'original_sha256' in config:
        raise ValueError('A linha de base é carregada exclusivamente do artefato publicado')
    if pareada:
        config = _config_nova(config, _original(config, casos, ordem))
    destino = _destino(config)
    previo = config.get('gasto_anterior_usd', 0)
    a = (carregar(config, casos, ordem) if destino.exists() or destino.is_symlink() else
         dict(config=config, execucoes=[], resumo=resumir([]), em_curso=None))
    linhas = a['execucoes']
    while True:
        reserva = _reserva(linhas)
        gasto = _somar(previo + reserva, a['resumo']['gasto_usd'])
        if gasto is None or gasto >= config['limite_usd']:
            print('Pausa: telemetria incompleta ou limite atingido. Solicitar decisão na PR.')
            return 2
        if len(linhas) == len(ordem):
            candidato = a['resumo']['candidato']
            print(f'Candidato: {candidato}' if candidato else 'Sem candidato. Consulte repeticoes.*.motivos.')
            return 0 if candidato else 1
        chave = ordem[len(linhas)]
        # Uma interrupção depois do envio nunca autoriza reenvio automático.
        a['em_curso'] = chave
        salvar(a, diretorio)
        caso, tecnica = chave['caso'], chave['tecnica']
        r = extrair_preparado(casos[caso][0], tecnica, prompts)
        linhas.append(registrar(chave, r.model_dump(), casos))
        a.update(em_curso=None, resumo=resumir(linhas))
        salvar(a, diretorio)
        print(f"{len(linhas)}/72 {caso} {tecnica} R{chave['repeticao']} "
              f"{'falha' if r.erro else 'ok'} US$ {a['resumo']['gasto_usd']} "
              f"reserva US$ {_reserva(linhas)} "
              f"acumulado US$ {_somar(previo + _reserva(linhas), a['resumo']['gasto_usd'])}", flush=True)


def _ponto(linha, fase):
    m = linha['medicao']
    ponto = m[fase].copy()
    ponto['criticos'] = [k for k, c in ponto['campos'].items() if c['critico']]
    if fase == 'final':
        ponto.update({k: m[k] for k in ('falha', 'revisar', 'pendencias', 'busca')})
        ponto['estado'] = (linha['execucao']['final'] or {}).get('estado')
    return ponto


def comparar(original, nova):
    pares = []
    # As duas listas já foram conferidas contra a mesma ordem da matriz.
    for a, b in zip(original['execucoes'], nova['execucoes'], strict=True):
        par = {k: a[k] for k in ('caso', 'tecnica', 'repeticao')}
        for fase in ('primeira', 'final'):
            antes, depois = _ponto(a, fase), _ponto(b, fase)
            delta = {k: depois[g][k]['acerto'] - v['acerto']
                     for g in ('campos', 'alertas') for k, v in antes[g].items()}
            par[fase] = dict(original=antes, nova=depois,
                             ganhos=[k for k in delta if delta[k] > 0],
                             perdas=[k for k in delta if delta[k] < 0])
        pares.append(par)
    v1, v2 = original['resumo'], nova['resumo']
    reserva = _reserva(nova['execucoes'])
    # O acumulado inclui os lotes anteriores e as reservas por cobrança desconhecida.
    return dict(original=v1, nova=v2, pares=pares, reserva_usd=reserva,
                acumulado_usd=_somar(nova['config']['gasto_anterior_usd'] + reserva, v2['gasto_usd']))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    modos = ('dev', 'resumo', 'dev-03b3', 'resumo-03b3', 'comparar')
    if len(args) != 1 or args[0] not in modos:
        print('Uso: python -m evals.rodar ' + '|'.join(modos), file=sys.stderr)
        return 2
    try:
        config, casos, prompts = preparar()
        ordem = list(matriz())
        modo = args[0]
        if modo in ('dev', 'resumo'):
            # A API legada ainda permite campanhas isoladas em destinos externos.
            publicado = DESTINO.resolve() == PUBLICADO.resolve() or (
                DESTINO.exists() and sha256(DESTINO.read_bytes()).hexdigest() == SHA_ORIGINAL)
            if publicado:
                a = _original(config, casos, ordem)
                if modo == 'dev':
                    print('Campanha original encerrada, sem candidato.')
                    return 1
            elif modo == 'resumo':
                a = carregar(config, casos, ordem, somente_leitura=True)
            if modo == 'resumo':
                print(json.dumps(a['resumo'], ensure_ascii=False))
                return 0
        if modo in ('resumo-03b3', 'comparar'):
            original = _original(config, casos, ordem)
            nova = carregar(_config_nova(config, original), casos, ordem, somente_leitura=True)
            resultado = comparar(original, nova) if modo == 'comparar' else nova['resumo']
            print(json.dumps(resultado, ensure_ascii=False))
            return 0
        DESTINO.parent.mkdir(exist_ok=True)
        fd = os.open(DESTINO.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return executar(fd, config, casos, ordem, prompts, pareada=modo == 'dev-03b3')
        finally:
            os.close(fd)
    except (OSError, ValueError, KeyError, TypeError) as erro:
        print(f'Campanha bloqueada: {type(erro).__name__}. Confira integridade, configuração, '
              'execução em curso e gasto registrado.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
