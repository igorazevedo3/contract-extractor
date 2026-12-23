# Extrator de contratos — plano de implementação

> Para agentes: usar `executing-plans` para execução acompanhada ou `subagent-driven-development` se Igor escolher delegação. Uma onda por vez.

**Objetivo:** publicar uma demo reproduzível e comparar três técnicas de prompting com o mesmo extrator.

**Arquitetura:** [fluxo B](03-fluxo.md), com checagens locais e uma rodada de correção por ferramentas. Medir antes e depois dessa rodada, antes da revisão humana.

**Stack:** Python, OpenAI Responses API, Pydantic, pypdf, pytest e Streamlit Community Cloud. [Especificação e metas](especificacao.md).

## Regras comuns

- Apenas contratos públicos reutilizáveis ou sintéticos, sem dados pessoais ou de clientes. Sem OCR. Modelo `gpt-5.4-mini-2026-03-17`, esforço `none`. Teto médio de US$ 0,05 por contrato, incluindo correção.
- Antes da primeira execução, congelar todos os documentos, gabaritos e partições. Antes da avaliação final, congelar também o candidato. Nenhum resultado humano entra na nota automática.
- A pasta inicial contém somente documentação. Antes de abrir a primeira PR, confirmar com Igor repositório remoto, base, autorização de instalação e versão Python compatível com a hospedagem. Proposta: `main`, `wave/NN-slug`, `uv`, `.python-version` compartilhado com CI, workflow `CI`, gate `./scripts/verify.sh` sem rede nem chave durante os testes.
- Por onda: aprovar aceite antes do código, abrir PR em rascunho, escrever teste que falha, implementar o mínimo e repetir o teste. Registrar em `docs/decisoes.md` o que foi decidido, alternativa, motivo, falhas e correções. Commits pequenos por responsabilidade.
- Publicar cada pedido de validação de Igor na PR da onda, com instruções e resultado esperado. No chat, compartilhar apenas o status e o link.
- Só entregar para revisão com gate local e CI do último commit verdes. Explicar cada parte e seu motivo, incluir passos manuais e resultado esperado na PR. Igor testa e faz o merge; aguardar ordem para a próxima onda.

## Plano operacional

| ID | Branch proposta | Entrega | Depende de | Estado |
|---|---|---|---|---|
| 01 | `wave/01-risco` | Provar correção e abstenção | Aprovação da Etapa 4 | Done |
| 02 | `wave/02-extracao` | Ficha completa com evidências | 01 | Done |
| 03 | `wave/03-evals` | Comparação em desenvolvimento | 02 | Done |
| 03B | `wave/03b-melhorias` | Corrigir erros de extração e repetir a comparação em D | 03 | Done |
| 04 | `wave/04-demo` | Revisão interativa | Candidato aprovado em D | Done |
| 05 | `wave/05-lancamento` | Avaliação reservada e publicação | 04 | Done, reprovado em H |
| 06 | `wave/06-lp-chave` | Apresentação do case e leitura com a chave do visitante | 05 | In progress |

Estados: `Backlog` → `In progress` → `Done`. Todas as ondas são obrigatórias para lançamento.

### 01 — O modelo corrige o preço sem inventar um total?

**Aceite:** em D01, recuperar a mensalidade correta com evidência; em D02, manter o total ausente; em D03, encaminhar preços conflitantes para revisão. Comprovar o limite de uma rodada e o registro das chamadas. Se falhar, parar e revisar o desenho com Igor.

- [x] Primeiro escrever `evals/dev/`, `evals/manifesto.json` e dois exemplos separados em `evals/exemplos/`. Preparar H em pacote separado sob guarda de Igor. Revisar origem, gabaritos, cobertura e hashes com Igor antes de rodar o extrator. Guardar no repositório só o compromisso de integridade de H até a abertura.
- [x] Criar `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `scripts/verify.sh` e `.github/workflows/ci.yml`. Em `tests/test_risco.py`, simular troca de parcela por total, argumento inválido e conflito persistente. Rodar `uv run pytest tests/test_risco.py` antes e depois da implementação.
- [x] Em `extrator/risco.py`, implementar `provar(texto: str) -> dict` com preço, trecho, pendências e eventos. Rodar primeiro a extração natural de D01–D03. Se não houver erro espontâneo, injetar troca de valores em teste separado para exercitar a ferramenta real, sem contar isso como ganho do prompt.
- [x] **Igor:** seguir o [roteiro da PR #1](https://github.com/igorazevedo3/contract-extractor/pull/1#issuecomment-7915268370) para validar a entrega antes do merge. A prova testa viabilidade, não mede superioridade.

### 02 — Extração completa

**Objetivo obrigatório:** transformar texto ou PDF em uma ficha com 11 campos e três tipos de alerta, preservando o que foi confirmado mesmo quando outro campo requer revisão.

| ID | Aceite antes da implementação | Como verificar |
|---|---|---|
| AC01 | Preservar página e parágrafo no PDF e parágrafo no texto. Rejeitar entrada vazia, PDF corrompido ou página sem texto antes da API. | D09 em PDF e TXT; arquivos inválidos simulados com zero chamadas. |
| AC02 | Emitir os 11 campos da [especificação](especificacao.md), com tipos canônicos e evidências literais localizáveis. | D01 distingue parcela e total. D02 mantém total ausente. Valor sem suporte não pode ser confirmado. |
| AC03 | Isolar divergências de CNPJ, datas, aritmética ou preços. Lacunas críticas geram revisão. | D03 mantém ambos os preços como evidências da pendência e preserva as partes confirmadas. Simular dígito inválido, datas invertidas e soma inconsistente. |
| AC04 | Sinalizar multa, renovação automática e rescisão com aviso, uma vez por categoria e com trecho aplicável. | D10–D12 como excertos; testar negação, repetição e citação inexistente. |
| AC05 | Preservar a primeira resposta, corrigir apenas itens afetados e revalidar no máximo uma rodada. | Simular conflito persistente, argumento inválido, recusa e falha de API. Conferir que nenhum erro vira ficha vazia aprovada. |
| AC06 | Entregar CLI com resultado automático, custo e duração por chamada. Eventos sem texto, prompt ou segredo. | Rodar D01, D03 e D09; verificar regressões da Onda 01, gate local e CI sem chave. |

**Limites:** a técnica desta onda é zero-shot. A comparação de prompts fica na Onda 03 e a revisão interativa na 04. O conjunto H permanece fechado.

- [x] Em `tests/test_extracao.py`, cobrir PDF textual, página sem texto, CNPJ inválido, datas invertidas, negação de multa, trecho inexistente, recusa e estouro da rodada. Rodar `uv run pytest tests/test_extracao.py`.
- [x] Em `extrator/documento.py`, `schema.py`, `validacao.py` e `pipeline.py` dentro de `extrator/`, generalizar a prova em `extrair(entrada: str | bytes, tecnica: str) -> Execucao`. `Execucao` contém primeira resposta, ficha final ou erro e eventos sem conteúdo sensível. Reutilizar a correção da prova.
- [ ] **Igor:** executar `uv run --env-file .env python -m extrator.pipeline D01`, repetir com D03 e D09; localizar a evidência de preço, conferir a pendência do conflito e abrir a página do PDF indicada na ficha.

### 03 — Comparação em D

**Aceite:** matriz de 12 contratos × 3 técnicas × 2 repetições = 72 execuções completas, com duas medições por execução. Falhas permanecem visíveis. Bloquear seleção se nenhuma variante passar.

| ID | Critério verificável antes da implementação | Prova esperada |
|---|---|---|
| AC01 | Usar D01–D12 e verificar o manifesto antes da primeira chamada. D09 entra só como PDF. Dois exemplos exclusivos do few-shot. | Testes de integridade, ordem reproduzível com semente registrada e 72 combinações únicas de caso, técnica e repetição. H fica fechado. |
| AC02 | Comparar zero-shot, few-shot e CoT com o mesmo modelo, esforço, formato de resposta, entrada e política de correção. | Inspecionar requisições simuladas. Só a instrução de extração e os exemplos variam. Registrar as versões dos prompts. |
| AC03 | Pontuar a proposta inicial e a ficha automática final, antes da revisão humana. Preservar omissões, conflitos e erros. | Testar preço trocado, total inventado, citação errada e ausência correta. Contar acertos recuperados, regressões e pendências. |
| AC04 | Calcular acerto e precisão por campo, precisão e cobertura dos alertas, com contagens por técnica e repetição. | Parear alertas por caso e categoria. Exibir também o recorte D10–D12, que mede cláusulas isoladas. Denominador vazio é não aplicável. |
| AC05 | Somar tokens e custos de todas as chamadas, incluindo correção e cache. Medir tempo desde a entrada até cada ponto, mediana e p95. | Recalcular um caso com ferramenta. Sem correção, a primeira chamada entra uma vez no custo final. Marcar qualquer execução ou telemetria faltante. |
| AC06 | Publicar `evals/resultados/dev.json` auditável e aplicar os [limites da especificação](especificacao.md#lançamento-todos-os-critérios-precisam-passar) por repetição. | Só concorrem variantes aprovadas nas duas repetições. Menor custo médio, depois mediana de latência e ordem fixa. Se nenhuma passar, registrar os motivos e encerrar sem candidato. |

**Regra de pontuação aprovada por Igor:** comparar o valor textual com o gabarito após normalizar apenas caixa e espaços. Manter datas e centavos exatos. A evidência precisa ser localizável no original e conter o trecho aceito do respectivo campo ou alerta, permitindo contexto adicional na citação. Exibir separadamente valor divergente, diferença apenas de rótulo ou pontuação e evidência divergente. Exemplo: em D01, incluir a palavra “Pagamento” na citação é permitido; incluí-la no valor se o gabarito começa em “até” é uma diferença de valor. Manter essa regra fixa durante a campanha.

**Orçamento da campanha em D:** após cada execução, persistir o resultado e o custo acumulado. A partir de US$ 1,00, pausar antes da próxima execução e solicitar decisão na PR. A última execução pode ultrapassar esse valor. A retomada deve considerar o gasto anterior. Se faltar telemetria, pausar sem presumir custo zero.

**Leitura do resultado:** a diferença entre a proposta inicial e a ficha final inclui validação local e eventual rodada de ferramenta. Identificar os casos que acionaram a ferramenta. As 72 execuções representam 12 documentos, não 72 contratos independentes.

**Resultado técnico:** [campanha concluída, sem candidato](../evals/README.md). Lançamento bloqueado. H permanece fechado.

- [x] Em `tests/test_metricas.py`, conferir que 9 acertos entre 10 previstos e 12 esperados dão 90% de precisão e 75% de cobertura; testar categoria correta com trecho errado, custo da segunda chamada e bloqueio de H.
- [x] Criar `extrator/prompts.py`, `evals/metricas.py` e `evals/rodar.py`. Consumir `Execucao`, comparar com o gabarito e salvar contagens por campo, risco, custo, latência, correções e regressões. Rodar `uv run pytest tests/test_metricas.py`.
- [ ] **Igor:** conferir `evals/resultados/dev.json` via `uv run --offline --no-sync python -m evals.rodar resumo`; recalcular um campo e a soma dos custos e conferir a reprovação das três técnicas.

### 03B — Melhorias orientadas pelos erros em D

**Objetivo obrigatório:** reduzir erros críticos e recuperar acertos em pagamento, objeto, identificação das partes e vigência. Comparar o extrator revisado com a [linha de base](../evals/README.md) da Onda 03. A entrega é uma comparação auditável, mesmo se o lançamento continuar bloqueado.

**Diagnóstico anterior ao código.** Somando três técnicas e duas repetições, pagamento era esperado em 42 observações. Houve 2 acertos, 15 divergências classificadas como rótulo/pontuação, 21 outras diferenças de valor e 4 omissões. Separadamente, em D06 e D08 houve 11 preenchimentos indevidos em 12 observações. Os documentos deixam orçamento ou cronograma para definição posterior. Em D07, o valor de objeto divergiu nas seis execuções. Em D06, nomes e início tiveram erros de evidência com valor correto. São repetições de poucos documentos; H permanece fechado.

| ID | Critério de aceite antes da implementação | Verificação |
|---|---|---|
| AC01 | Distinguir prazo ou vencimento acordado de condição ainda por definir. Separar valor literal do trecho de apoio. | Casos inéditos de vencimento, orçamento futuro e frase mista com condição válida. Não rejeitar só porque o verbo está no futuro. |
| AC02 | Impedir que rótulos genéricos sejam confirmados como nomes. Melhorar recorte do objeto e contexto de partes, datas e CNPJs. | Testar referências sem nome, nomes com rótulo, escopo com obrigações adjacentes e datas com papéis distintos. |
| AC03 | Aplicar mudanças comuns às três técnicas. Manter modelo, esforço, schema, ferramentas, limite de correção, exemplos, dados, pontuação e metas. | Testes offline de regressão, inclusive preços e alertas. O extrator não consulta IDs, respostas de D ou regras por contrato. |
| AC04 | Preservar `evals/resultados/dev.json` byte a byte e manter seu recálculo offline no commit `a14b46a`. Gravar a nova campanha em arquivo próprio (`dev-03b.json`, interrompido, `dev-03b2.json` e `dev-03b3.json`). | Bloquear sobrescrita e retomada incompatível. Conferir o SHA-256 original `b637ac1b4589d41ddf4fbf5e03d2fd57c0862fe4ab46a68398635d438597e9b3`. |
| AC05 | Repetir em D a mesma matriz e ordem de 72 combinações, após validar a pausa e a retomada. | Parear caso, técnica, repetição e etapa. Pausar antes da próxima execução se faltar telemetria ou o gasto atingir o limite autorizado. |
| AC06 | Mostrar ganhos e regressões por campo, erros críticos, alertas, custo, latência e carga de revisão. | Recalcular offline, destacar D10–D12 e aplicar a mesma seleção por repetição. Sem aprovação, documentar os motivos e manter o lançamento bloqueado. |

**Orçamento aprovado (opção A):** pausa de US$ 1,00 no acumulado das campanhas 03 e 03B. A primeira custou US$ 0,28385805. A margem inicial para a 03B era US$ 0,71614195. A pausa é verificada após cada execução. Exibir separadamente o custo da nova campanha. O limite de seleção de US$ 0,05 por contrato continua independente.

**Primeiro lote, pausado na execução 12/72:** D06, CoT, repetição 1. Telemetria de busca incompleta. [Registro da ocorrência](decisoes.md). O lote fica encerrado e preservado em `dev-03b.json`; seu recálculo é feito no commit `c027786`.

**Retomada aprovada por Igor (23/12/2026), somente offline:** [novas tentativas](especificacao.md#lançamento-todos-os-critérios-precisam-passar) para falhas transitórias, registro do tipo de erro, reserva de US$ 0,01 por cobrança desconhecida e correção de citações com reticências. O novo lote usa `evals/resultados/dev-03b2.json` e a mesma matriz de 72 combinações. Parte de US$ 0,3406348 acumulados, já com a reserva da busca de D06, e mantém a pausa em US$ 1,00. Estimativa: US$ 0,28.

**Resultado (23/12/2026):** Igor autorizou a execução paga. [Campanha completa, sem candidato](../evals/README.md): 72 execuções, US$ 0,3525333, acumulado de US$ 0,6931681. Erros críticos caíram de 14 para 0 e pagamento subiu de 2/42 para 42/42. Few-shot e CoT passaram em uma repetição cada. AC05 e AC06 cumpridos; a Onda 04 segue bloqueada por falta de candidato.

**Terceiro lote, autorizado por Igor (23/12/2026):** aceitar CNPJ no formato oficial com pontuação, conferindo os mesmos dígitos, e citar o parágrafo inteiro na periodicidade. Nova matriz de 72 combinações em `evals/resultados/dev-03b3.json`. A pausa acumulada sobe de US$ 1,00 para US$ 1,50. Critérios de seleção, gabaritos, métrica e prompts não mudam. Estimativa: US$ 0,35 sobre US$ 0,6931681. O lote anterior é recalculado no commit `34b4042`.

**Resultado do terceiro lote (23/12/2026):** [few-shot é o candidato em D](../evals/README.md), aprovado nas duas repetições. 72 execuções, US$ 0,3329193, acumulado de US$ 1,0260874. AC01–AC06 cumpridos. A Onda 04 fica liberada após validação e merge de Igor. H permanece fechado.

**Sequência:** testes de regressão → ajustes comuns → verificação de isolamento e orçamento → campanha autorizada → relatório pareado. A melhoria observada em D orienta o desenvolvimento; a avaliação de generalização continua reservada para H na Onda 05.

### 04 — Demo e revisão humana

**Objetivo obrigatório:** permitir que alguém confira a ficha contra o contrato, resolva dúvidas e baixe o resultado, sem chave e sem alterar o que foi medido. O padrão atende quem não é técnico; o modo técnico mostra como funciona. [Tela aprovada](04-tela.md).

| ID | Critério de aceite antes da implementação | Verificação |
|---|---|---|
| AC01 | O modo público é o padrão, funciona sem chave e não oferece upload nem conversa livre. Texto só no formulário de correção. | Teste que falha em qualquer chamada de rede, inclusive com `OPENAI_API_KEY` presente. |
| AC02 | Mostrar gravações reais do candidato few-shot em D01, D03, D06 e D09, identificadas como gravações. | Conferir o hash de `dev-03b3.json` e do documento antes de exibir. |
| AC03 | Conversa guiada ao lado do contrato, com trechos destacados, dúvidas e riscos em linguagem comum. | Testar D09 em PDF, trecho repetido e texto com HTML, que deve aparecer como texto. |
| AC04 | Corrigir com evidência ou manter pendente, revalidando com as regras do extrator. Conferir de novo datas invertidas e soma de parcelas. | Resolver D03 escolhendo cada preço. Recusar valor sem trecho, trecho inexistente e valor divergente. |
| AC05 | Baixar o resumo em texto e, no modo técnico, a ficha em JSON com a lista de alterações humanas. Desfazer alterações. | Ficha válida no schema; gravação idêntica byte a byte depois da revisão. |
| AC06 | Modo local, ativado por `DEMO_LOCAL=1`, aceita PDF e texto, usa few-shot e mostra custo ou erro. | Transporte simulado: sucesso, PDF ilegível antes da API e falha da API. Um clique gera uma extração. |
| AC07 | O candidato aprovado não muda. | Nenhuma alteração em `extrator/`, `evals/` ou `uv.lock` da raiz. `resumo-03b3` reproduz few-shot. Versões de `openai`, `pydantic` e `pypdf` iguais nos dois locks. |
| AC08 | Modo técnico, desligado por padrão: comparação de prompts, etapas com custo, regras e JSON com evidências. | Ligar e desligar sem perder a revisão. No modo local, sem comparação, que não existe para contrato novo. |

**Isolamento da demo.** O hash da campanha inclui o `uv.lock` da raiz: adicionar o Streamlit ali bloquearia o recálculo e mudaria o ambiente do candidato antes de H. A demo fica em `demo/app.py` com `demo/pyproject.toml` e `demo/uv.lock` próprios, em vez de `app.py` na raiz. O Community Cloud [procura dependências primeiro na pasta do arquivo de entrada](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies). `./scripts/verify.sh` e o CI passam a rodar os dois ambientes.

**Dependência nova:** Streamlit, já escolhido na [stack](03-stack.md), versão 1.69.0, só no ambiente da demo. Aprovado por Igor em 23/12/2026.

**Decisão sobre o campo objeto (Igor, 23/12/2026):** manter o candidato. O validador confere se o texto existe no contrato, não se ele descreve o serviço, e poderia confirmar um título de cláusula. O few-shot não cometeu esse erro em nenhuma campanha. O risco segue aberto para H.

**Fora do escopo:** publicar, tornar o repositório público, abrir H, mudar prompts ou regras do extrator.

- [x] **Igor:** aprovar a tela, a dependência e a decisão sobre o campo objeto.
- [x] Escrever `demo/test_demo.py` antes da implementação. Criar `demo/app.py` e a revisão reutilizando `validar`.
- [x] **Igor:** abrir a demo sem chave, resolver o contrato com dois preços e baixar o resumo. Reabrir o exemplo e confirmar que a alteração não foi gravada no original.

### 05 — Avaliação reservada e publicação

**Objetivo obrigatório:** medir uma única vez, em contratos inéditos, se o candidato few-shot pode ser lançado. Publicar o resultado, seja qual for. **Critérios aprovados por Igor em 23/12/2026, antes do código.**

| ID | Critério de aceite antes da implementação | Verificação |
|---|---|---|
| AC01 | Congelar antes de abrir H. Extrator, prompts, exemplos, avaliador e dependências são os mesmos que aprovaram few-shot em D. | Comparar com os hashes de `dev-03b3.json`. Qualquer diferença bloqueia a campanha. |
| AC02 | Conferir H antes da primeira chamada: manifesto igual ao compromisso `fe8c0ff7…`, oito casos e hash de cada arquivo. | Um modo de conferência informa só se passou, sem mostrar conteúdo. Testar arquivo alterado, faltante e extra com um pacote fictício. |
| AC03 | Executar 8 × 3 × 2 = 48 combinações, uma única vez, em `evals/resultados/final.json`. Retomar sem repetir chamadas. | Transporte simulado: interrupção, pausa por gasto, artefato completo e tentativa de segunda campanha. |
| AC04 | Decidir só pelo few-shot, com todos os [limites](especificacao.md#lançamento-todos-os-critérios-precisam-passar) em cada repetição. As outras técnicas aparecem como comparação e não podem substituí-lo. | Reprovar por erro crítico, execução faltante, telemetria ausente e limite não atingido em uma só repetição. |
| AC05 | `README.md` e `README.en.md` (hoje `README.pt.md` e `README.md`) com os mesmos números, tirados dos artefatos, e as limitações. | Teste compara os números dos dois arquivos com os artefatos. |
| AC06 | Preparar a publicação: clone limpo, demo sem chave, histórico sem segredos e licença definida. | Rodar o roteiro em um clone novo. Tornar público e publicar são ações de Igor. |

**Código separado.** A decisão e a campanha ficam em `evals/lancamento.py`, com o comando `python -m evals.lancamento`, e não em `evals.rodar final`. O hash da campanha inclui `rodar.py` e `metricas.py`: mudar qualquer um deles invalidaria o congelamento e o recálculo de D.

**Amostra pequena.** H garante no mínimo três valores por campo. Onde houver três ou quatro, um único erro já fica abaixo de 80% e reprova. A regra não muda agora: foi definida antes dos resultados. Uma reprovação é possível mesmo com um extrator bom, e uma aprovação não prova generalização ampla.

**Gasto:** cerca de US$ 0,22 pela média da última campanha (confiança moderada, depende do tamanho dos contratos). O acumulado iria de US$ 1,03 para cerca de US$ 1,25, dentro da pausa de US$ 1,50. A execução exige autorização própria de Igor.

**Se reprovar:** registrar as falhas e não lançar o extrator como aprovado. H deixa de ser inédito; uma nova tentativa exige outro conjunto reservado.

**Decisões de Igor (23/12/2026):** manter o candidato sem corrigir o campo objeto, com o risco aceito para H. Licença MIT para o código; os excertos da AGU (D10–D12) e os eventuais excertos públicos de H mantêm a licença de origem.

**Falhas durante a campanha:** depois das novas tentativas já previstas, uma execução que falha conta como falha e reprova o lançamento. O programa para em seguida, e a retomada segue da próxima combinação. Uma chamada interrompida no meio não é reenviada: exige decisão na PR.

**Fora do escopo:** ajustar prompts, regras ou limites depois de abrir H.

- [x] **Igor:** decidir sobre o campo objeto, a licença e os critérios acima.
- [x] Escrever `tests/test_lancamento.py` antes de `evals/lancamento.py`, com um pacote fictício no lugar de H.
- [x] Registrar o commit congelado e obter o CI verde. Só então **Igor** coloca H em uma pasta fora do repositório e autoriza a campanha.
- [x] Rodar a campanha, arquivar `final.json` e H, e escrever os dois README.
**Resultado (23/12/2026):** [reprovado](../evals/README.md). 48 execuções, US$ 0,30163725, acumulado de US$ 1,3277. O extrator não é lançado como aprovado. Igor decidiu publicar o projeto com a reprovação em destaque.

- [x] **Igor:** conferir uma linha do relatório contra os README, testar o clone limpo e a demo sem chave. Após aprovação, CI e merge, publicar no Community Cloud e conferir o endereço público.

### 06 — Apresentação do case e chave do visitante

**Objetivo:** quem abre o endereço entende a proposta, sabe como avaliar e pode ler um contrato próprio com a própria chave. Mesmo roteiro dos outros cases da IAMV.

| ID | Critério de aceite | Verificação |
|---|---|---|
| AC01 | O endereço principal abre na apresentação, em português e inglês. A demo fica em `/demo`. | Teste das duas páginas e percurso no navegador, no computador e no celular. |
| AC02 | Os quatro exemplos seguem grátis e sem chave. | Os testes da onda 04 continuam passando, com a rede bloqueada. |
| AC03 | A chave do visitante não é gravada nem aparece na tela, no log ou no JSON. | Servidor falso que devolve a chave na mensagem de erro, como a OpenAI faz. |
| AC04 | Uma leitura com a chave do visitante nunca usa outra, mesmo com várias pessoas ao mesmo tempo ou com `OPENAI_API_KEY` no ambiente. | Teste com seis leituras simultâneas e com a chave do ambiente presente. |
| AC05 | Cores, fontes, logo e assinatura da IAMV. | Conferência visual. |
| AC06 | O candidato medido não muda, e os números da apresentação saem dos artefatos. | Hash das fontes e teste que compara cada número. |
| AC07 | Depois de um merge, a página no ar usa o código novo sem reiniciar o app. Acrescentado depois da falha no eSocial. | Trocar os arquivos com o processo ligado, com e sem visitante conectado, e teste que falha sem a proteção. |

**Fora do escopo:** traduzir a demo, mudar o extrator e refazer a avaliação.
