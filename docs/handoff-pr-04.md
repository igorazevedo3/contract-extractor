# Handoff · PR #4 · Onda 03B — melhorias orientadas pelos erros em D

> **Registro histórico de 22/12/2026.** Igor decidiu a continuidade em 23/12/2026. O estado atual está no [plano](plano.md) e em [decisões](decisoes.md). Os comandos `dev-03b` e `resumo-03b` abaixo só funcionam no commit `c027786`; o novo lote usa `dev-03b2` (pago) e `resumo-03b2`.

**22/12/2026 · Pausada por telemetria incompleta.** A [PR #4](https://github.com/igorazevedo3/contract-extractor/pull/4) está em rascunho. O próximo agente deve verificar a [decisão pendente de Igor](https://github.com/igorazevedo3/contract-extractor/pull/4#issuecomment-7955529623) e reproduzir o estado offline. **Não iniciar chamadas pagas, repetir D06, liberar H ou fazer merge.** A autorização anterior cobria uma matriz e a pausa já ocorreu.

## 1. Onde retomar

- Repositório privado `igorazevedo3/contract-extractor`. Branch existente `wave/03b-melhorias` sobre `main` em `a6f9a97`. Código executado `1049508`; artefato parcial e decisões em `c0277862d109f66ebca3f8475920e99b30363361`. Este handoff é posterior e documental.
- Igor é o dono do produto, valida o comportamento e faz o merge. O agente sucessor investiga, implementa o que for aprovado e entrega evidência revisável. Pedidos de validação ficam **na PR**, com alternativas, recomendação e próximos passos. No chat, status e link. Usar PT-BR e explicar o código em linguagem simples.
- Histórico: [PR #1 — prova de risco](https://github.com/igorazevedo3/contract-extractor/pull/1), [#2 — ficha completa](https://github.com/igorazevedo3/contract-extractor/pull/2), [#3 — primeira campanha](https://github.com/igorazevedo3/contract-extractor/pull/3) integradas. Esta é a **PR #4, Onda 03B**, não a Onda 04 de interface.
- Ler nesta ordem: [plano, seção 03B](plano.md), [especificação e critérios de lançamento](especificacao.md), [decisões e falhas](decisoes.md), [relatório original](../evals/README.md), [grafo](03-fluxo.md), [stack](03-stack.md). O README de evals descreve a v1; para comandos atuais prevalece o código desta branch.

Em clone autenticado, conferir a árvore antes de trocar de branch. Não descartar trabalho local. No ambiente original, SSH falhou; o GitHub CLI autenticado por HTTPS funcionou.

```bash
git status -sb
gh pr view 4 --repo igorazevedo3/contract-extractor --comments
git fetch origin wave/03b-melhorias
git switch wave/03b-melhorias
git log -1 --oneline
git merge-base --is-ancestor c027786 HEAD
gh pr view 4 --json headRefOid,isDraft,state,mergeStateStatus
```

Conferir `git rev-parse HEAD` contra `headRefOid` e o SHA no comentário de handoff. Se divergirem, investigar antes de escrever. Não recriar a branch. Se houver decisão mais recente de Igor, registrá-la e ajustar o plano antes de executar.

## 2. O que aconteceu na campanha

O projeto extrai 11 campos e três categorias de risco de contratos de serviços em PT-BR. O SDK OpenAI chama a Responses API com Pydantic; Python confere evidências, CNPJ, datas e preços. Pode haver uma rodada de busca local e correção dos itens divergentes. Uma execução pode somar três chamadas ao modelo. O SDK está com `max_retries=0`.

| Marco | Estado verificado |
|---|---|
| [Onda 03](../evals/resultados/dev.json) | 72/72 execuções, 128 chamadas, US$ 0,28385805 pelos tokens. Nenhuma técnica elegível. |
| [03B parcial](../evals/resultados/dev-03b.json) | 11 completas, 1 falha, 60 não iniciadas. 19 eventos de API, 18 com custo conhecido. Nenhum candidato selecionável. |
| Ordem executada | Repetição 1: D09, D11 e D05 nas três técnicas; D06 zero-shot e few-shot concluídos. D06 `cot` interrompido. |
| Entrada da falha | `execucoes[11]`, proposta inicial obtida, 1.048 tokens de entrada, 591 de saída, custo US$ 0,00344550. A etapa `busca` falhou após 19.956,69 ms. A correção não foi executada. |
| Erro disponível | `Falha na API OpenAI. Confira OPENAI_API_KEY e acesso.` É uma mensagem genérica. Não há status HTTP, categoria específica ou identificador para atribuir causa. Não concluir que foi timeout, saldo, autenticação ou rate limit. |
| Orçamento | US$ 0,04677675 conhecidos na 03B, **já incluindo** a extração da combinação interrompida. Subtotal das duas campanhas **US$ 0,33063480 + custo desconhecido da busca**. Não há saldo exato confirmado. |
| Último registro local | Gravação observada em 22/12/2026, aproximadamente 14:49 UTC. Usar como referência de conciliação, não como timestamp exato do provedor. |

O arquivo contém `em_curso: null` porque a falha já foi persistida. `resumo.gasto_usd: null` impede a próxima chamada. Isso difere de um processo interrompido durante o envio (`em_curso` preenchido), também bloqueado. **Não editar o JSON para desbloquear.** Mesmo conciliando o gasto, completar as 60 restantes não aprovaria este lote: a execução obrigatória falhou e `resumir` veta a seleção. O resultado parcial não mede se as melhorias venceram a v1.

## 3. Reprodução segura sem chamadas ao modelo

Linux/POSIX (`fcntl`), Python 3.12 em `.python-version`, `uv`, `uv.lock`, CI em [ci.yml](../.github/workflows/ci.yml). Se necessário em clone novo e com instalação autorizada, `uv sync --frozen`. Na raiz, sem carregar `.env`:

```bash
./scripts/verify.sh
sha256sum evals/resultados/dev.json evals/resultados/dev-03b.json
uv run --offline --no-sync python -m evals.rodar resumo | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r["faltantes"],r["gasto_usd"],r["candidato"])'
uv run --offline --no-sync python -m evals.rodar resumo-03b | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r["faltantes"],r["gasto_usd"],r["candidato"])'
```

Esperado: `0 0.28385805 None` e `60 None None`. A soma dos eventos conhecidos pode ser auditada sem carregar o SDK:

```bash
python3 -c 'import json,decimal; a=json.load(open("evals/resultados/dev-03b.json"),parse_float=decimal.Decimal); e=[v for x in a["execucoes"] for v in x["execucao"]["eventos"]]; print(len(e),sum(v["custo_usd"] is None for v in e),sum(v["custo_usd"] for v in e if v["custo_usd"] is not None))'
```

Esperado: 19 eventos, 1 sem custo, subtotal 0,04677675. Hashes SHA-256 externos dos arquivos, na ordem dos comandos:

```text
b637ac1b4589d41ddf4fbf5e03d2fd57c0862fe4ab46a68398635d438597e9b3  evals/resultados/dev.json
ef405145f27baa1f13d78e04a148a5d3841758be22934ebdd05a261a3ddbfbf1  evals/resultados/dev-03b.json
```

`comparar` só funciona com duas matrizes completas. `dev` está protegido contra nova execução da v1; `dev-03b` é o modo **pago** e deve permanecer parado. `uv --offline` restringe o gerenciador de pacotes, não bloqueia a rede do SDK. A CLI de extração também é paga. Os testes usam transporte simulado.

## 4. Escopo e mapa de implementação

| Aceite | Implementação e armadilhas | Estado |
|---|---|---|
| AC01 · Pagamento | [pipeline.py:33](../extrator/pipeline.py#L33), [validacao.py:102–159](../extrator/validacao.py#L102): distinguir vencimento acordado, orçamento futuro e prazo recusado. “Não admite prorrogação” não cancela o prazo. | Testado offline |
| AC02 · Entidades e evidências | [validacao.py:40–101](../extrator/validacao.py#L40), `validar` em `:255`: validar papel, data e recorte do objeto, preservar o contexto. “A parte contratante” não nomeia empresa; “Cliente Azul Ltda.” pode nomear. | Testado offline |
| AC03 · Comparabilidade | `extrair(entrada: str \| bytes, tecnica: str) -> Execucao`. O ajuste de extração é comum. Mesma correção, modelo `gpt-5.4-mini-2026-03-17`, esforço `none`, ferramentas, schema, exemplos e [métricas](../evals/metricas.py). | Preservado |
| AC04 · Isolamento | [rodar.py:50–161](../evals/rodar.py#L50): manifesto, hashes de fontes e prompts, v1 somente leitura, configuração, checksum, gravação atômica. Alterar fontes pode invalidar até o recálculo histórico; conferir antes de modificar. | Hashes conferidos |
| AC05 · Campanha | [rodar.py:162](../evals/rodar.py#L162): trava, checkpoint, sequência e gasto acumulado. [risco.py:34](../extrator/risco.py#L34) abre o evento antes da chamada; a duração fica registrada mesmo com exceção. [pipeline.py:102](../extrator/pipeline.py#L102) reduz `OpenAIError` a mensagem genérica. | **Pausado** |
| AC06 · Comparação | [rodar.py:195–222](../evals/rodar.py#L195): pareamento por caso, técnica, repetição e etapa, com ganhos, perdas e custos. [metricas.py:152–225](../evals/metricas.py#L152): reprovação e seleção. | **Pendente** |

Referências Git: `d669df7` aceite; `c8672e7` extração; `23c4c9f` executor; `e111eec`, `0e78031`, `52edaa1`, `d7b2566` e `1049508` correções de negativas, nomes genéricos e ressalvas encadeadas; `c027786` persistência da pausa. `git diff a6f9a97...HEAD --stat` mostra a superfície da PR.

**Verificação registrada:** 199 testes passaram, sendo 61 de recortes, 7 de campanha 03B, 74 de extração, 19 de integridade, 23 de métricas e 15 da prova de risco. [CI do checkpoint](https://github.com/igorazevedo3/contract-extractor/actions/runs/51087679251). Para reproduzir os testes da onda: `uv run --offline --no-sync python -m pytest tests/test_recortes.py tests/test_campanha_03b.py`. O CI verde verifica software e proteções; não aprova a campanha parcial.

## 5. Decisões e próximos passos

**Aprovado:** [opção A](https://github.com/igorazevedo3/contract-extractor/pull/4#issuecomment-7954742082), uma nova matriz de 72 combinações em D com pausa por telemetria incompleta ou ao atingir US$ 1,00 acumulado, aferido após cada combinação. **Pendente:** conciliação, alteração de política de falhas, retry e nova campanha. A última conversa recomendou a alternativa C (resiliência + campanha independente); não houve autorização para executá-la. O pedido seguinte foi este handoff.

1. Verificar a resposta de Igor na [discussão da pausa](https://github.com/igorazevedo3/contract-extractor/pull/4#issuecomment-7955529623). Se não houver decisão, parar após o diagnóstico offline. A conciliação pede apenas custo confirmado ou indicação de que o painel não permite determinar a cobrança. Não pedir chave, captura com dados sensíveis ou acesso à conta. Um total de projeto só ajuda se período e uso forem isoláveis.
2. **Se autorizado**, implementar primeiro observabilidade offline com TDD. Classificar conexão, timeout, limite de requisições, saldo, autenticação e erro do provedor somente com sinais disponíveis. Guardar categoria, etapa, duração, status e ID seguro quando fornecidos. Não salvar payload, texto integral de exceção, cabeçalhos ou credenciais. Conferir documentação do SDK instalado antes de definir campos de erro.
3. **Se aprovado em separado**, testar retry limitado e espera progressiva apenas para falhas transitórias com reenvio seguro e custo conciliado. Não reenviar automaticamente pedidos de cobrança incerta. Testar 401/403, 429 por quota versus limite temporário, 5xx e timeout sem rede. Somar todas as tentativas. Não confundir retry de transporte com a rodada única de correção semântica. Registrar na comparação qualquer mudança de política.
4. Preservar `dev.json` e `dev-03b.json` byte a byte. Antes de alterar o executor, planejar leitura versionada dos hashes históricos: `_original` e `_recalcular` rejeitam incompatibilidades, inclusive mudanças em `risco.py`. Não desligar a validação. Um novo lote precisa de identidade, destino e orçamento aprovados, com gasto acumulado de **todos** os lotes anteriores. O executor atual só soma v1 e 03B. Não há hoje um comando seguro para uma terceira campanha.
5. Só após decisão explícita sobre conciliação e autorização paga, executar eventual nova matriz independente. Manter a falha no histórico; não substituir apenas a combinação ruim ou selecionar resultados entre lotes. Medir custo, latência, carga de revisão, erros críticos, correções e regressões por campo. Guardar a versão da política e explicar diferenças experimentais.

## 6. Regras de entrega para o sucessor

- Respeitar [os limites congelados](especificacao.md#lançamento-todos-os-critérios-precisam-passar) nas duas repetições, separadamente. A primeira campanha reprovou as três técnicas, inclusive por pagamentos ausentes preenchidos em D06/D08. Não flexibilizar a pontuação. Relatar D10–D12 separadamente. Os 12 casos D são de desenvolvimento; exemplos E não são casos avaliados. Os oito H ficam com Igor, fora do repositório, até a Onda 05. Não procurar nem abrir H agora.
- Uma onda, uma branch, uma PR. Igor aprova o escopo e testa. Nada de merge, auto-merge, fila ou fechamento pelo agente. Não escrever na base, reescrever histórico alheio, fazer force push, alterar produção, apagar dados ou testes, expor segredos, instalar dependências ou mudar schema sem autorização. Só usar conteúdo público reutilizável ou sintético.
- Para alterações autorizadas: registrar aceite antes do código, teste que falha, implementação mínima, testes específicos e `./scripts/verify.sh`. Registrar decisões, alternativas, motivo e falhas em `docs/decisoes.md`. Revisar o diff e o último SHA do CI. Evidenciar: todos os critérios cumpridos, gate verde, ausência de desvio de escopo, testes do comportamento novo e respeito aos limites. Atualmente AC05–06 impedem o aceite final.
- Ao concluir, atualizar a **mesma** PR: IDs e arquivos, interfaces preservadas, explicação didática, testes e contagens, links de CI concluído, riscos e decisões, evidências reais e roteiro de teste pré/pós-merge. O preview aqui é a CLI local. Atualizar o [comentário funcional](https://github.com/igorazevedo3/contract-extractor/pull/4#issuecomment-7954626506). Só tirar do rascunho após aceite técnico. Aguardar validação, merge e nova ordem de Igor. Onda 04 = Streamlit; Onda 05 = avaliação reservada e publicação. README final bilíngue com métricas reais.
