# Decisões e ocorrências

## Onda 01 — abertura

| Decidi | Em vez de | Por quê |
|---|---|---|
| Começar com o repositório privado | Torná-lo público na abertura | Igor quer revisar o material antes de publicar. |
| Curadoria de H em contexto isolado, fora do Git | Preparar as duas partições na mesma conversa | Manter os casos finais fora do ajuste dos prompts. Igor revisa e guarda o pacote. |
| Congelar somente depois da revisão dos gabaritos | Rodar o extrator enquanto montamos os casos | As respostas do modelo poderiam influenciar o gabarito. |

**Ocorrência:** o primeiro envio por SSH falhou por autenticação. O envio por HTTPS com o GitHub CLI funcionou sem alteração da configuração global.

**Curadoria:** Igor aprovou o congelamento e a inclusão de D10–D12 com resultados discriminados. São citações de modelos administrativos da AGU. Avaliam cláusulas isoladas, não contratos comerciais completos. O pacote H permanece externo.

**Verificação:** o primeiro teste em paralelo encontrou arquivos ainda em preparação. Depois da integração, ampliamos a verificação para cobrir as citações e comparar o PDF com sua transcrição. O Git interpretou a tabela de referências do PDF como texto; marcamos PDFs como binários para preservar os bytes do documento.

## Onda 01 — prova de risco

| Decidi | Em vez de | Por quê |
|---|---|---|
| Validar o rótulo junto ao preço | Aceitar qualquer preço encontrado no texto | Parcela e total podem estar no mesmo parágrafo. A regra da prova cobre rótulos antes de valores em BRL. |
| Simular o transporte HTTP nos testes | Substituir o SDK inteiro | Exercitar a montagem das requisições e a interpretação da resposta sem custo de API. |
| Se nenhuma rodada natural ocorrer, injetar a troca em execução separada | Contabilizar uma recuperação artificial como acerto natural | Verificar o caminho de correção sem contaminar a comparação. |

**Falha encontrada na revisão:** a CLI devolvia sucesso mesmo se D01 continuasse em revisão. Ela só verificava erros técnicos na execução natural. Agora exige D01 e D02 completos e D03 em revisão por conflito de parcela. Os testes cobrem também a falha de correção injetada.

### Prova real · 21/12/2026 · código `5b77818`

Uma execução natural por caso com `gpt-5.4-mini-2026-03-17`. Custos calculados a partir dos tokens retornados pela API e das tarifas de referência da [stack](03-stack.md). A duração soma apenas as chamadas ao modelo.

| Caso | Resultado | Chamadas | Entrada / saída em tokens | Duração | Custo em US$ |
|---|---|---:|---:|---:|---:|
| D01 | Parcela de R$ 3.200 e total de R$ 38.400 confirmados | 1 | 398 / 64 | 3.406,21 ms | 0,00058650 |
| D02 | Mensalidade de R$ 875,50, sem calcular o total | 1 | 363 / 39 | 988,72 ms | 0,00044775 |
| D03 | Proposta inicial de R$ 1.480; parcela final nula e conflito sinalizado | 3 | 1.114 / 198 | 3.576,79 ms | 0,00172650 |

Em D03, o código detectou R$ 1.480 no parágrafo 2 e R$ 1.840 no 4. Após uma rodada com `buscar_evidencias`, a validação manteve os dois trechos para revisão. Essa divergência espontânea dispensou a injeção de falha. O teste confirma que o fluxo evita confirmar um dos preços arbitrariamente. Não isola o ganho da ferramenta sobre a regra local.

## Onda 02 — ficha completa

| Decidi | Em vez de | Por quê |
|---|---|---|
| Separar proposta do modelo e ficha validada | Deixar o modelo decidir se um campo está confirmado | Uma divergência de preço não descarta a identificação das partes. |
| Localizar a citação no original | Confiar em números de página gerados pelo modelo | No PDF, o bloco é a linha inicial do trecho na página. No TXT, é um parágrafo separado por linha vazia. |
| Reusar o ciclo de ferramenta da prova e aplicar só as mudanças solicitadas | Refazer a ficha inteira | Limita a uma rodada e preserva campos confirmados. A ferramenta devolve todos os parágrafos como contexto, com custo adicional em textos longos. |

**O que falhou:** D02 gerou revisão desnecessária por citar as parcelas sem apresentar um total. D09 oscilou na periodicidade e no trecho da parcela. Explicitamos que preço total precisa estar escrito e que frequência semanal é `outra`. Permitimos verificar o parágrafo de uma citação de preço curta apenas quando o valor e o papel são inequívocos. Uma nova execução por si só não isola o efeito desses ajustes.

**Regressões encontradas na revisão:** confundimos assinatura com início, perdemos quantidades por extenso e deixamos a negação de uma cláusula cancelar outra. Adicionamos testes inclusive para distinguir “multa indevida” de “multa por cobrança indevida”. São regras locais: novas redações e PDFs em colunas ainda podem gerar erros.

### Verificação funcional zero-shot · código `44f257a`

| Caso | Resultado observado | Chamadas | Custo calculado (US$) |
|---|---|---:|---:|
| D01 | Completo, parcela R$ 3.200 e total R$ 38.400 | 1 | 0,00283950 |
| D02 | Completo, parcela R$ 875,50 e total ausente | 1 | 0,00225525 |
| D03 | Revisar preço, duas evidências conflitantes após uma rodada | 3 | 0,00638100 |
| D09 | PDF completo, parcela R$ 900, total R$ 7.200 na página 1, bloco 9; três tipos de alerta | 1 | 0,00264450 |

Custos baseados nos tokens da API e nas tarifas da stack. A tabela mostra a última execução de desenvolvimento, sem as tentativas anteriores. O estado `completo` significa que as checagens locais não encontraram pendências. A precisão por campo será medida na Onda 03.

## Onda 03 — comparação em D · 22/12/2026

| Decidi | Em vez de | Por quê |
|---|---|---|
| Manter valores estritos com diagnóstico de rótulo/pontuação | Aceitar uma redação aproximada | Igor quis identificar diferenças superficiais sem mudar a nota. |
| Permitir contexto adicional na citação localizada | Exigir limites idênticos aos do gabarito | Uma frase inteira pode sustentar um valor mais curto. |
| Usar os exemplos verificados em memória | Reler os arquivos a cada chamada | Evitar que um arquivo alterado no meio da campanha mude o prompt. |
| Persistir a execução antes do envio e depois da resposta | Reiniciar o lote após interrupção | Evitar duplicação de gasto. Igor autorizou pausa ao atingir US$ 1,00, conferido após cada execução. |

**Falhas no avaliador corrigidas antes da campanha:** uma recusa podia deixar outra técnica ser selecionada; datas toleravam espaços extras; o diagnóstico classificava prefixos incompatíveis como rótulo. Os testes agora cobrem esses casos.

**Decisão de lançamento:** [nenhum candidato em D](../evals/README.md). Os alertas passaram depois das verificações, mas todas as técnicas preencheram pagamento onde o documento adiava a definição. O próximo ajuste recomendado é distinguir termos acordados de condições futuras e recortar o valor literal separadamente da evidência. Preservar a campanha como referência, sem alterar as notas nem abrir H.

## Onda 03B — campanha pausada · 22/12/2026

| Decidi | Em vez de | Por quê |
|---|---|---|
| Separar condição temporal e evidência ampla | Flexibilizar o avaliador | Preservar a comparação com a Onda 03 e distinguir o vencimento de uma negociação futura. |
| Conferir a ressalva e o sujeito da negativa | Descartar o prazo sempre que houver “não” | A revisão encontrou tanto propostas sem aceite quanto prazos válidos que não admitem prorrogação. |
| Conferir o papel e preservar o contexto da razão social | Tratar “a parte contratante” como nome | Rótulos compostos podem ser genéricos, enquanto “Cliente” pode fazer parte da razão social. |
| Usar arquivo separado e somar o gasto anterior | Reiniciar o orçamento ou sobrescrever a linha de base | Igor aprovou a opção A da PR #4, com pausa acumulada em US$ 1,00 ou telemetria incompleta. |

**Ocorrência:** no código `1049508`, a extração inicial de D06, CoT, repetição 1, retornou. A chamada seguinte, que solicitava a ferramenta, falhou após 19.956,69 ms sem informar tokens ou custo. O SDK registrou erro genérico; a causa e a eventual cobrança são desconhecidas. A pausa ocorreu após 11 execuções completas e uma falha, com 60 combinações por iniciar. O registro parcial foi preservado em [dev-03b.json](../evals/resultados/dev-03b.json).

**Conciliação:** 18 chamadas com custo conhecido somam US$ 0,04677675 na 03B, incluindo US$ 0,00344550 da extração de D06 interrompida na etapa seguinte. Com US$ 0,28385805 da campanha original, o subtotal é US$ 0,33063480. O custo total permanece desconhecido. O resumo offline (`uv run --offline --no-sync python -m evals.rodar resumo-03b`) informa `gasto_usd: null`. A falha continua na matriz e bloqueia a seleção mesmo se o custo for conciliado. A decisão de continuidade fica na PR #4.

## Onda 03B — ajustes antes do novo lote · 23/12/2026

| Decidi | Em vez de | Por quê |
|---|---|---|
| Repetir até duas vezes só falhas transitórias, registrando cada uma | Manter zero tentativas ou usar o retry do SDK | Uma falha de rede invalidava o lote inteiro e, na Onda 05, poderia consumir H. O retry do SDK não deixa registro das tentativas. |
| Reservar US$ 0,01 por tentativa sem custo informado | Bloquear até conciliar no painel ou presumir zero | As demais buscas custaram no máximo US$ 0,00095. A reserva é uma folga estimada, não um teto garantido de cobrança. |
| Aceitar reticências somente nas bordas da citação | Aceitar trechos aproximados | O miolo continua literal e localizável. Corte interno ou texto inventado segue rejeitado. |
| Recalcular o lote interrompido no commit `c027786` | Criar leitura versionada no executor | O hash fixo já garante a integridade. Menos código para manter. |

**Regressão encontrada em D05, CoT, repetição 1:** o modelo abreviou as citações com “...” e a ficha perdeu as duas partes e os dois CNPJs, mesmo após a correção. Não ocorreu nas 72 propostas da Onda 03. O prompt agora pede trechos sem cortes. A mesma proposta gravada passa sem pendências no validador atual.

**Reprocessamento offline:** as 72 propostas da Onda 03 no validador atual, sem a etapa de correção, deram 42/42 em pagamento (antes 2/42) e nenhum erro crítico (antes 14). Few-shot e CoT atenderiam aos limites nas duas repetições; zero-shot, em uma. É um indício, não um resultado: as propostas vêm do prompt antigo e as regras foram ajustadas nesses mesmos documentos.

Para recalcular o lote interrompido sem custo:

```bash
git worktree add --detach /tmp/lote-03b c027786
(cd /tmp/lote-03b && uv sync --frozen && uv run --offline --no-sync python -m evals.rodar resumo-03b)
git worktree remove /tmp/lote-03b
```

### Novo lote · 23/12/2026 · código `cd48530`

A campanha terminou sem falhas de API, portanto as novas tentativas não foram acionadas. [Nenhum candidato](../evals/README.md). O custo ficou 25% acima da estimativa de US$ 0,28 porque houve 38 rodadas de correção, contra 28 na Onda 03; a estimativa partia de poucas combinações do lote interrompido.

**O que o reprocessamento anterior não previu:** ele usou propostas do prompt antigo. Com o prompt novo, o modelo pontuou CNPJs em 7 execuções, contra 3 na Onda 03, e o validador rejeita esse formato. Não está demonstrado que o prompt causou o aumento. Lição: o replay offline testa as regras, não o comportamento do modelo sob outro prompt.

**Não alteramos o extrator depois da campanha**, para manter o artefato recalculável e deixar a escolha do próximo passo com Igor.

### Terceiro lote · 23/12/2026 · código `537a798`

| Decidi | Em vez de | Por quê |
|---|---|---|
| Remover a pontuação do CNPJ só no formato oficial | Reforçar o prompt | A regra é determinística e não altera o comportamento do modelo. Dígitos e papel seguem conferidos. |
| Citar o parágrafo na periodicidade | Aceitar evidência mais curta no avaliador | Mesmo tratamento de partes e datas, sem mexer na métrica. O recorte citado ainda precisa sustentar o valor. |
| Subir a pausa acumulada para US$ 1,50 | Manter US$ 1,00 | O lote cruzaria o limite antes de terminar. Igor autorizou. |

**Resultado:** [few-shot aprovado nas duas repetições](../evals/README.md). Zero-shot também passou, com custo médio maior. CoT foi reprovado por confirmar um título de cláusula como objeto em D10.

**Risco registrado, sem correção:** o validador aceita como objeto qualquer texto literal do documento. Corrigir agora mudaria o candidato aprovado e exigiria nova campanha. A decisão precisa ser tomada antes de abrir H.

## Onda 05 — avaliação final · 23/12/2026 · código `5d4b93d`

| Decidi | Em vez de | Por quê |
|---|---|---|
| Encerrar como reprovado e publicar o resultado | Corrigir as regras e medir de novo em H | H só vale uma vez. Ajustar agora repetiria o erro que o teste revelou. |
| Manter os limites | Relativizar por causa da amostra pequena | Foram definidos antes dos resultados. |
| Publicar H com o resultado | Mantê-lo privado | Permite recalcular as notas. Igor autorizou. |

**Resultado:** [reprovado nas duas repetições](../evals/README.md). As regras recusaram respostas certas do modelo por não conhecerem a redação.

**O que faríamos diferente:** reservar parte dos casos de desenvolvimento para conferir cada regra nova, e preferir checagens gerais (o trecho existe, o valor está nele) a listas de expressões. São hipóteses, ainda não testadas.

## Onda 06 — apresentação do case e chave do visitante · 23/12/2026

| Decidi | Em vez de | Por quê |
|---|---|---|
| Abrir na apresentação do case, com a demo em `/demo` | Abrir direto na demo | Quem chega sem contexto precisa saber o que é, o que foi medido e como avaliar. |
| Ler contratos novos na demo pública só com a chave do visitante | Oferecer uma cota paga por Igor | A demo já era de graça com exemplos gravados, e o gasto continua zero. |
| Carregar uma cópia do pipeline e trocar, só nela, o cliente da OpenAI | Dar um parâmetro de chave a `extrair` | `extrator/` está travado por hash. Mudar uma linha impediria recalcular as notas. A cópia recusa ler sem a chave do visitante, então nunca cai na do ambiente. |
| Recarregar os módulos quando os arquivos mudam | Reiniciar o app a cada merge | O Streamlit Cloud troca os arquivos sem reiniciar o Python. No eSocial, isso derrubou a pergunta ao vivo depois do merge. |
| Guardar a chave em uma variável por thread | Usar `OPENAI_API_KEY` | A variável de ambiente é uma só para todos os visitantes do servidor. |
| Enviar chave, contrato e botão em um só formulário | Deixar cada campo se enviar sozinho | O percurso no navegador mostrou que a chave se perdia para quem usa Tab: o foco vai para o botão de mostrar a senha, e o Streamlit não envia o campo. |
| Limitar o contrato a 100 mil letras e 5 MB | Aceitar qualquer tamanho | O texto inteiro pode ir até três vezes ao LLM, na conta do visitante. |
| Apresentar a reprovação como ponto de partida da melhoria contínua, com os números na tela | Esconder ou só lamentar | Pedido de Igor. O resultado não invalida a solução, e a melhoria só convence se a pessoa vê de onde ela parte. |
| `README.md` em inglês e `README.pt.md` em português | Manter o português como principal | Igor escolheu o mesmo padrão para os quatro cases. |

### Topo sem clique no ar, em 23/12/2026

- **O que aconteceu:** no computador, os botões e links do topo não respondiam no endereço publicado. Igor achou no teste depois do merge.
- **Causa:** a hospedagem põe uma barra própria, com Fork, GitHub e menu, por cima do topo. Na máquina ela não aparece, e por isso os testes passaram.
- **Correção:** a barra saiu da tela. O link do repositório já está na página do case.
- **Como testar daqui em diante:** abrir com `--client.toolbarMode developer`, que mostra uma barra no mesmo lugar.
