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
