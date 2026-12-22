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
from extrator.pipeline import FERRAMENTA, INSTRUCOES, extrair_preparado
from extrator.prompts import TECNICAS, instrucao
from extrator.risco import MODELO
from extrator.schema import Execucao, Proposta

from .metricas import TARIFA, medir, resumir


RAIZ = Path(__file__).resolve().parent
DESTINO = RAIZ / 'resultados/dev.json'
MANIFESTO = 'b829f1edffa22eb8b8ba269d8d401150cb44cdfa3c98131dedd04fbe61ba6628'
SEMENTE = 20260317
LIMITE = 1.0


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
    prompts = MappingProxyType({**{t: instrucao(INSTRUCOES, t, arquivos) for t in TECNICAS},
                                'correcao': INSTRUCOES})
    config = dict(manifesto_sha256=MANIFESTO, arquivos={g: manifesto[g] for g in ('dev', 'exemplos')},
                  modelo=MODELO, effort='none', store=False, max_retries=0, max_correcoes=1,
                  ferramenta=FERRAMENTA, schema=Proposta.model_json_schema(), semente=SEMENTE,
                  tarifa_usd_milhao=TARIFA, limite_usd=LIMITE, fontes_sha256=hashes,
                  prompts_sha256={k: sha256(v.encode()).hexdigest() for k, v in prompts.items()},
                  atribuicao={k: {c: g[c] for c in ('fonte', 'permissao')}
                              for k, (_, g, _) in casos.items() if g['origem'] == 'publico'})
    return config, casos, prompts


def salvar(artefato, diretorio):
    with NamedTemporaryFile(dir=DESTINO.parent, delete=False) as tmp:
        tmp.write(json.dumps(artefato, ensure_ascii=False, allow_nan=False).encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, DESTINO)
    os.fsync(diretorio)


def registrar(chave, r, casos):
    _, g, documento = casos[chave['caso']]
    return dict(**chave, execucao=r, medicao=medir(g, documento, r))


def carregar(config, casos, ordem, *, somente_leitura=False):
    a = json.loads(DESTINO.read_bytes())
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


def executar(diretorio, config, casos, ordem, prompts):
    a = (carregar(config, casos, ordem) if DESTINO.exists() else
         dict(config=config, execucoes=[], resumo=resumir([]), em_curso=None))
    linhas = a['execucoes']
    while True:
        gasto = a['resumo']['gasto_usd']
        if gasto is None or gasto >= LIMITE:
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
              f"{'falha' if r.erro else 'ok'} US$ {a['resumo']['gasto_usd']}", flush=True)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args not in (['dev'], ['resumo']):
        print('Uso: python -m evals.rodar dev|resumo', file=sys.stderr)
        return 2
    try:
        config, casos, prompts = preparar()
        ordem = list(matriz())
        if args == ['resumo']:
            a = carregar(config, casos, ordem, somente_leitura=True)
            print(json.dumps(a['resumo'], ensure_ascii=False))
            return 0
        DESTINO.parent.mkdir(exist_ok=True)
        fd = os.open(DESTINO.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return executar(fd, config, casos, ordem, prompts)
        finally:
            os.close(fd)
    except (OSError, ValueError, KeyError, TypeError) as erro:
        print(f'Campanha bloqueada: {type(erro).__name__}. Confira integridade, configuração, '
              'execução em curso e gasto registrado.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
