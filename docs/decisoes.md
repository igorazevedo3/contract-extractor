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
