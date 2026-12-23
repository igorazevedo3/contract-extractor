# Extrator de contratos B2B em PT-BR — especificação

**Etapa 4 · proposta anterior ao código.** Os números abaixo são metas e tamanhos planejados, não resultados. Referências: [expectativas](01-expectativas.md), [fluxo B](03-fluxo.md), [stack](03-stack.md) e [plano](plano.md).

## Problema e usuário

Quem revisa contratos de serviços precisa localizar obrigações, distinguir parcelas de totais e conferir alertas sem reler todo o documento. A entrega é uma ficha JSON com evidências verificáveis. Para o tech lead, o experimento responde quais campos melhoram com outro prompt e quanto a correção acrescenta. Os alertas orientam a revisão, sem emitir parecer jurídico.

## Contrato de saída

Todas as chaves são obrigatórias. `Ficha` é o resultado de uma entrada legível. A aplicação calcula estados e valida referências; o modelo apenas propõe valores e trechos.

| Estrutura | Chaves e tipos |
|---|---|
| `Ficha` | `documento_id: string`, `campos: Campos`, `alertas: Alerta[]`, `pendencias: Pendencia[]`, `estado: completo ou revisar` |
| `Campos` | Um `Campo` por chave da lista abaixo, sem chaves extras |
| `Campo` | `valor: string, inteiro ou null` conforme a chave, `situacao: confirmado, ausente ou pendente`, `evidencias: Evidencia[]` |
| `Evidencia` | `pagina: inteiro ou null`, `paragrafo: inteiro`, `trecho: string` literal; índices a partir de 1, página nula em texto simples |
| `Alerta` | `tipo: multa, renovacao_automatica ou rescisao_com_aviso`, `evidencias: Evidencia[]` não vazia, um alerta por tipo |
| `Pendencia` | `alvo: string` (chave, categoria ou `documento`), `motivo: string`, `evidencias: Evidencia[]` com os trechos candidatos disponíveis |

**Chaves de Campos:** `contratante`, `contratada`, `cnpj_contratante`, `cnpj_contratada`, `objeto`, `inicio`, `fim`, `valor_parcela_centavos`, `valor_total_centavos`, `periodicidade`, `pagamento`. Valores monetários em BRL são inteiros; as demais chaves são texto. Usar datas completas `AAAA-MM-DD`, CNPJ sem pontuação em maiúsculas, periodicidade `unica`, `mensal`, `trimestral`, `anual` ou `outra`. Objeto e condição de pagamento são trechos literais curtos. Não calcular datas ou totais ausentes.

Exemplo sintético: “12 parcelas mensais de R$ 2.000,00, total de R$ 24.000,00” corresponde a `valor_parcela_centavos=200000`, `valor_total_centavos=2400000` e `periodicidade=mensal`. Sem total escrito, o segundo valor é `null`.

## Critérios de aceite funcional

- Localmente, aceitar texto ou PDF textual público ou sintético. Preservar página e parágrafo. Em arquivo ilegível ou aparentemente incompleto, pedir nova entrada; não emitir sucesso parcial silencioso. Sem OCR.
- Confirmar só valor sustentado por trecho localizado, tolerando espaços e quebras de linha. `ausente` significa não encontrado; `pendente`, conflito ou dúvida. Ambos usam `null`. Falta de identificação de parte, preço ou início gera pendência. Qualquer pendência implica `revisar`.
- Conferir dígitos de CNPJ, ordem das datas e aritmética quando quantidade, parcela e total forem explícitos e comparáveis. Não trocar dígitos por suposição. Só alertar cláusulas afirmativas e aplicáveis: penalidade, prorrogação automática ou rescisão condicionada a aviso prévio. Negação explícita não conta.
- Preservar a primeira resposta. Com divergência verificável, permitir uma rodada de ferramenta local e correção dos itens afetados. Revalidar; se persistir, mostrar trecho e motivo. Recusa, falha de API ou saída inválida sem ficha recuperável gera erro explícito, nunca ficha vazia aprovada.
- Na revisão, permitir corrigir com evidência ou manter pendente. Revalidar antes de exportar. A demo pública usa apenas gravações identificadas de casos de desenvolvimento e funciona sem chave. Registrar eventos sem texto do contrato, prompts preenchidos ou segredos.

## Golden set e protocolo congelado

Antes da primeira execução do extrator, inclusive da prova de risco, Igor revisa os documentos e gabaritos completos. Congelar manifesto com ID, origem, permissão de uso, família de minuta, formato, partição e hash de cada documento e gabarito. Cada gabarito lista valores aceitos, ausências, conflitos, categorias presentes e trechos equivalentes aceitos. Casos sintéticos independentes de exemplos few-shot. Excluir dados pessoais e material de clientes.

| Partição | Sintéticos | Minutas públicas reutilizáveis | Uso |
|---|---:|---:|---|
| D01–D12 | 9 | 3 | Prova, ajustes, seleção e demonstração |
| H01–H08 | 6 | 2 | Avaliação final única após congelar o candidato |

Separar por família, inclusive versões PDF/texto. Em cada partição incluir ambos os formatos, preço mensal versus total, conflito, ausência, negação e contrato sem alerta. Garantir por partição pelo menos três positivos e três negativos por categoria e três valores presentes por campo. Igor guarda H fora do ambiente de desenvolvimento até o fechamento; CI e seleção leem apenas D. Falta de fonte permitida bloqueia o congelamento.

Executar cada combinação contrato × técnica duas vezes, alternando a ordem com semente registrada. Zero-shot: instrução sem exemplo. Few-shot: mesma instrução mais dois exemplos externos fixos. CoT: sem exemplos, instruir conferência por etapas, retornando só a mesma ficha. Fixar `gpt-5.4-mini-2026-03-17`, esforço `none`, schema, texto, ferramentas e política de correção. Comparar antes e depois da correção, sempre antes da revisão humana. Registrar falhas sem retirar tentativas do denominador.

## Lançamento: todos os critérios precisam passar

Aplicar os limites à saída automática final do candidato, em **cada repetição** de D e H separadamente. Se nenhuma variante passar em D, parar antes de abrir H. Entre as aprovadas em D, escolher a de menor custo médio; desempatar por menor latência mediana e depois por zero-shot, few-shot, CoT, nessa ordem. Congelar versão, prompts, exemplos e avaliador antes de comparar as três em H. Não trocar de vencedor com base em H.

| Indicador | Limite proposto |
|---|---|
| Fichas válidas e evidências localizáveis para todos os valores confirmados e alertas | 100% |
| Acerto de cada campo nos casos com valor esperado, contando omissão como erro | ≥ 80% por campo |
| Valores incorretos confirmados em partes, CNPJs, datas ou valores monetários; preenchimentos em campos ausentes ou conflitantes | Zero |
| Alertas com categoria e evidência corretas | Precisão e cobertura globais ≥ 90% cada; cobertura ≥ 75% por categoria |
| Custo médio de LLM por contrato, incluindo tentativas e correção | ≤ US$ 0,05 |

Medir também **precisão por campo** (acertos entre valores confirmados). Um acerto exige valor canônico e evidência aceita. Normalizar espaços e caixa no texto, comparar centavos e datas exatamente. Para alertas, parear por contrato e categoria; evidência errada gera um falso positivo e um falso negativo. Precisão = acertos / previstos; cobertura = acertos / esperados. Denominador vazio é “não aplicável”, nunca aprovação automática. Informar contagens junto às taxas.

Registrar tokens de entrada, cache e saída por chamada, tarifa datada, custo somado e latência ponta a ponta mediana e p95, sem tempo humano. Sem limite de latência nesta versão. Mostrar correções úteis, regressões e carga de revisão. Se uma execução exigida falhar ou faltar telemetria, não liberar.

**Novas tentativas (regra aprovada por Igor em 23/12/2026, antes da nova campanha; vale para D e H).** Conexão, timeout, limite temporário (429 sem quota esgotada), 408 e 5xx permitem até duas novas tentativas do mesmo pedido, com esperas de 2 e 10 segundos. A execução só falha se a terceira também falhar. Autenticação, quota, pedido inválido, recusa e saída inválida do modelo não repetem. Cada tentativa sem resposta fica registrada no evento, com tipo, status, código e duração, sem mensagem do provedor. A espera entra na latência ponta a ponta. A cobrança dessas tentativas é desconhecida: cada uma reserva US$ 0,01 no controle de pausa, exibido à parte. O custo usado na seleção soma apenas chamadas com tokens informados.

Se H reprovar, registrar falhas e exigir novo conjunto reservado para nova tentativa. A amostra é pequena; repetições não são contratos independentes.
