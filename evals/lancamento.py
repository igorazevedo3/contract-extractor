"""Avaliação final em H: uma campanha, só com o candidato congelado em D."""

import fcntl
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from extrator.documento import ler, localizar
from extrator.pipeline import extrair_preparado
from extrator.prompts import TECNICAS, TIPOS
from extrator.schema import Execucao

from . import rodar
from .metricas import CAMPOS, agregar, reprovar


COMPROMISSO = 'fe8c0ff772239bafefe9266ec7f4d743abbce1e9fa2ed0ec15f639287684e0f9'
SHA_CANDIDATO = '055ca5eca34a6ee775ad55dbb86542740a567d633130eb755add8bbc267f3384'
CANDIDATO = 'few-shot'
CASOS = tuple(f'H{i:02}' for i in range(1, 9))
RESERVADO = rodar.RAIZ / 'reservado'  # Destino de H no repositório, só depois da campanha.
DESTINO = rodar.RAIZ / 'resultados/final.json'
LIMITE = 1.5  # Acumulado de todas as campanhas, aprovado por Igor em 23/12/2026.


class Bloqueio(ValueError):
    """Motivo que pode ser exibido: nunca inclui conteúdo de H."""


def matriz():
    casos = list(CASOS)
    Random(rodar.SEMENTE).shuffle(casos)
    for rep in (1, 2):
        for i, caso in enumerate(casos):
            for j in range(3):
                yield dict(caso=caso, repeticao=rep, tecnica=TECNICAS[(i + j + rep - 1) % 3])


def _git(*args):
    return subprocess.run(['git', *args], cwd=rodar.RAIZ.parent, check=True,
                          capture_output=True, text=True).stdout


def _commit():
    sujos = [l for l in _git('status', '--porcelain', '--untracked-files=all').splitlines()
             if l[3:] != 'evals/resultados/final.json']
    if sujos:
        raise Bloqueio('Há mudanças sem commit. Congele o código antes da campanha.')
    return _git('rev-parse', 'HEAD').strip()


def _ja_publicado():
    return bool(_git('log', '--all', '--format=%H', '-1', '--', 'evals/resultados/final.json').strip())


def congelado():
    """Confirma que código, prompts e exemplos são os que aprovaram o candidato em D."""
    if sha256((rodar.RAIZ / 'resultados/dev-03b3.json').read_bytes()).hexdigest() != SHA_CANDIDATO:
        raise Bloqueio('Resultado de D alterado.')
    config, casos, prompts = rodar.preparar()
    ordem = list(rodar.matriz())
    try:
        nova = rodar._config_nova(config, rodar._original(config, casos, ordem))
        dev = rodar.carregar(nova, casos, ordem, somente_leitura=True)
    except ValueError as erro:
        raise Bloqueio('O código difere do que aprovou o candidato em D.') from erro
    if dev['resumo']['candidato'] != CANDIDATO:
        raise Bloqueio('Candidato inesperado em D.')
    anterior = nova['gasto_anterior_usd'] + dev['resumo']['gasto_usd'] + rodar._reserva(dev['execucoes'])
    familias = {g['familia'] for _, g, _ in casos.values()}
    return nova, prompts, round(anterior, 9), familias


def _hashes(no):
    """Pares arquivo → SHA-256, em qualquer nível do manifesto reservado."""
    if not isinstance(no, dict):
        return {}
    saida = {}
    for k, v in no.items():
        if isinstance(v, str) and len(v) == 64 and Path(k).suffix in ('.json', '.txt', '.pdf'):
            saida[k] = v
        else:
            saida |= _hashes(v)
    return saida


def _gabarito_valido(caso, g, documento):
    presentes = {k for k, v in g['campos'].items() if v is not None}
    return (g['id'] == caso and set(g['campos']) == set(CAMPOS) and set(g['alertas']) <= set(TIPOS)
            and set(g['conflitos']) <= set(CAMPOS) - presentes
            and set(g['evidencias']) == presentes | set(g['conflitos'])
            and all(trechos and all(any(localizar(documento, t)) for t in trechos)
                    for grupo in ('evidencias', 'alertas') for trechos in g[grupo].values()))


def abrir(pasta, familias=()):
    """Lê H conferindo cada byte contra o compromisso feito antes da primeira execução."""
    pasta = Path(pasta)
    if not pasta.is_dir():
        raise Bloqueio('Pasta de H não encontrada.')
    arquivos = {p.relative_to(pasta).as_posix(): p for p in pasta.rglob('*') if not p.is_dir()}
    if any(p.is_symlink() for p in arquivos.values()):
        raise Bloqueio('Link inesperado no pacote.')
    dados = {n: p.read_bytes() for n, p in arquivos.items()}
    manifestos = [n for n, d in dados.items() if sha256(d).hexdigest() == COMPROMISSO]
    if len(manifestos) != 1:
        raise Bloqueio('Nenhum arquivo corresponde ao compromisso registrado no repositório.')
    manifesto = json.loads(dados.pop(manifestos[0]))
    base = Path(manifestos[0]).parent
    esperados = {(base / n).as_posix(): h for n, h in _hashes(manifesto).items()}
    if set(esperados) != set(dados):
        raise Bloqueio(f'Arquivos diferentes dos listados: {len(set(esperados) - set(dados))} em falta, '
                       f'{len(set(dados) - set(esperados))} a mais.')
    divergentes = [n for n, h in esperados.items() if sha256(dados[n]).hexdigest() != h]
    if divergentes:
        raise Bloqueio(f'{len(divergentes)} arquivo(s) com hash divergente.')

    por_nome = {Path(n).name: d for n, d in dados.items()}
    if {Path(n).stem for n in por_nome} != set(CASOS) or len(por_nome) != len(dados):
        raise Bloqueio('O pacote não contém exatamente H01 a H08.')
    casos = {}
    for caso in CASOS:
        try:
            # Com PDF e TXT, o PDF é a entrada e o TXT é a transcrição, como em D09.
            entrada = por_nome.get(caso + '.pdf') or por_nome[caso + '.txt'].decode('utf-8-sig')
            g, documento = json.loads(por_nome[caso + '.json']), ler(entrada)
            valido = _gabarito_valido(caso, g, documento) and g['familia'] not in familias
        except (ValueError, KeyError, TypeError, AttributeError):
            valido = False
        if not valido:
            raise Bloqueio(f'{caso}: documento ou gabarito fora do formato esperado.')
        casos[caso] = entrada, g, documento
    return casos


def decidir(linhas):
    """Só o candidato decide. As outras técnicas são comparação."""
    tecnicas = {}
    for tecnica in TECNICAS:
        grupo = [l for l in linhas if l['tecnica'] == tecnica]
        s = tecnicas[tecnica] = agregar([l['medicao'] for l in grupo])
        s['repeticoes'] = {}
        for rep in (1, 2):
            r = agregar([l['medicao'] for l in grupo if l['repeticao'] == rep])
            # `reprovar` conta os 12 casos de D; aqui são 8. Os demais limites são os mesmos.
            incompleta = 'execuções incompletas ou inválidas'
            r['motivos'] = [m for m in reprovar(r) if m != incompleta]
            if r['execucoes'] != len(CASOS) or r['falha'] or r['final']['validas'] != len(CASOS):
                r['motivos'].insert(0, incompleta)
            r['aprovada'] = not r['motivos']
            s['repeticoes'][str(rep)] = r
        s['aprovada'] = all(r['aprovada'] for r in s['repeticoes'].values())

    eventos = [e for l in linhas for e in l['execucao']['eventos']]
    custos = [e['custo_usd'] for e in eventos]
    sem_custo = custos.count(None)
    tentativas = sum(len(e.get('falhas', [])) for e in eventos)
    faltantes = 6 * len(CASOS) - len(linhas)
    motivos = [f'{CANDIDATO}, repetição {k}: {m}' for k, r in tecnicas[CANDIDATO]['repeticoes'].items()
               for m in r['motivos']]
    if faltantes:
        motivos.append('matriz incompleta')
    if any(t['falha'] for t in tecnicas.values()):
        motivos.append('falha em execução obrigatória')
    if any(t['final']['sem_telemetria'] for t in tecnicas.values()):
        motivos.append('telemetria incompleta')
    return dict(candidato=CANDIDATO, aprovado=not motivos, motivos=motivos, faltantes=faltantes,
                gasto_usd=None if sem_custo else round(sum(custos), 9),
                gasto_conhecido_usd=round(sum(c for c in custos if c is not None), 9),
                # Chamada que esgotou as tentativas já tem as suas em `falhas`.
                reserva_usd=round(rodar.RESERVA * (tentativas + sum(
                    e['custo_usd'] is None and not e.get('falhas') for e in eventos)), 9),
                tecnicas=tecnicas)


def _config(dev, anterior, commit):
    return dict(candidato_sha256=SHA_CANDIDATO, reservado_sha256=COMPROMISSO, commit=commit,
                lancamento_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                modelo=dev['modelo'], tarifa_usd_milhao=dev['tarifa_usd_milhao'],
                fontes_sha256=dev['fontes_sha256'], prompts_sha256=dev['prompts_sha256'],
                tentativas=dev['tentativas'], semente=rodar.SEMENTE,
                gasto_anterior_usd=anterior, limite_usd=LIMITE)


def salvar(a):
    a = dict(a, sha256=rodar._digest(a))
    with NamedTemporaryFile(dir=DESTINO.parent, delete=False) as tmp:
        tmp.write(json.dumps(a, ensure_ascii=False, allow_nan=False).encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, DESTINO)


def carregar(casos, dev, anterior, commit=None):
    """Refaz as notas a partir das respostas salvas; qualquer diferença bloqueia."""
    a = json.loads(DESTINO.read_bytes())
    if a.pop('sha256', None) != rodar._digest(a):
        raise Bloqueio('Resultado final alterado.')
    if a['config'] != _config(dev, anterior, commit or a['config']['commit']):
        raise Bloqueio('Código, candidato ou commit diferente do início da campanha.')
    ordem = list(matriz())
    linhas = []
    for chave, l in zip(ordem, a['execucoes']):
        if any(l[k] != v for k, v in chave.items()):
            raise Bloqueio('Ordem incompatível.')
        linhas.append(rodar.registrar(chave, Execucao.model_validate(l['execucao']).model_dump(), casos))
    if len(a['execucoes']) > len(ordem) or linhas != a['execucoes'] or decidir(linhas) != a['resumo']:
        raise Bloqueio('As notas salvas não conferem com as respostas.')
    return a


def _informar(r):
    print(f"{CANDIDATO}: {'APROVADO' if r['aprovado'] else 'REPROVADO'} em H. "
          f"Gasto US$ {r['gasto_conhecido_usd']}, reserva US$ {r['reserva_usd']}.")
    for m in r['motivos']:
        print('- ' + m)
    return 0 if r['aprovado'] else 1


def executar(casos, dev, prompts, anterior):
    commit = _commit()
    if DESTINO.exists():
        a = carregar(casos, dev, anterior, commit if json.loads(DESTINO.read_bytes())['resumo']['faltantes'] else None)
    elif _ja_publicado():
        raise Bloqueio('H já foi usado: existe um resultado final no histórico.')
    else:
        a = dict(config=_config(dev, anterior, commit), execucoes=[], resumo=decidir([]), em_curso=None)
    if a['em_curso']:
        raise Bloqueio('Uma chamada foi interrompida. Não há reenvio automático; decidir na PR.')
    ordem, linhas = list(matriz()), a['execucoes']
    while len(linhas) < len(ordem):
        r = a['resumo']
        acumulado = anterior + r['gasto_conhecido_usd'] + r['reserva_usd']
        if acumulado >= LIMITE:
            print(f'Pausa: acumulado de US$ {acumulado:.4f} atingiu o limite. Decidir na PR.')
            return 2
        chave = a['em_curso'] = ordem[len(linhas)]
        salvar(a)
        x = extrair_preparado(casos[chave['caso']][0], chave['tecnica'], prompts)
        linhas.append(rodar.registrar(chave, x.model_dump(), casos))
        a.update(em_curso=None, resumo=decidir(linhas))
        salvar(a)
        print(f"{len(linhas)}/{len(ordem)} {chave['caso']} {chave['tecnica']} R{chave['repeticao']} "
              f"{'falha' if x.erro else 'ok'}", flush=True)
        if x.erro and len(linhas) < len(ordem):
            print('Pausa: a execução falhou e conta como falha. Rodar de novo segue da próxima.')
            return 2
    return _informar(a['resumo'])


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] not in ('conferir', 'rodar', 'resumo') or len(args) > 2 or (
            len(args) == 1 and args[0] != 'resumo'):
        print('Uso: python -m evals.lancamento conferir PASTA | rodar PASTA | resumo [PASTA]', file=sys.stderr)
        return 2
    try:
        dev, prompts, anterior, familias = congelado()
        casos = abrir(args[1] if len(args) == 2 else RESERVADO, familias)
        if args[0] == 'conferir':
            pdfs = sum(isinstance(e, bytes) for e, _, _ in casos.values())
            print(f'Pacote íntegro: {len(casos)} contratos, {pdfs} em PDF. Candidato: {CANDIDATO}, igual ao de D.')
            return 0
        if args[0] == 'resumo':
            return _informar(carregar(casos, dev, anterior)['resumo'])
        fd = os.open(DESTINO.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return executar(casos, dev, prompts, anterior)
        finally:
            os.close(fd)
    except Bloqueio as erro:
        print(f'Bloqueado: {erro}', file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as erro:
        print(f'Bloqueado: {type(erro).__name__}.', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
