# Avaliação do extrator

**Situação em 23/12/2026: reprovado em H, sem lançamento como aprovado.** Few-shot passou em D e não passou nos contratos inéditos.

## Campanha final em H · Onda 05

[Artefato](resultados/final.json) gerado no código `5d4b93d`: 48 execuções completas, nenhuma falha de API e US$ 0,30163725. O acumulado das campanhas é US$ 1,3277, com US$ 0,01 de reserva.

Few-shot, com as repetições somadas:

| Medida | Primeira resposta do modelo | Depois das regras |
|---|---:|---:|
| Campos corretos | 114/124 | 106/124 |
| Alertas corretos | 18/18 | 16/18 |
| Erros críticos | 10 | 4 |

As duas repetições reprovaram pelos mesmos motivos: contratante e contratada com valor incorreto, objeto, total e pagamento abaixo de 80%, e alertas abaixo do limite por causa da rescisão com aviso.

| Erro na ficha final | Ocorrências | Causa |
|---|---:|---|
| Pagamento em H02, H04, H06 e H08 | 8 | Modelo certo, recusado: a regra não reconhece a redação |
| Total em H05 | 2 | Modelo certo, recusado: "perfazendo" não é um rótulo conhecido |
| Rescisão em H03 | 2 | Modelo certo, recusado: a regra pede "aviso", o texto diz "avisar" |
| Objeto em H06, H07 e H08 | 5 | Recorte mais longo que o aceito no gabarito |
| Contratada em H08 | 2 | Texto de formulário em branco aceito como nome |
| Periodicidade em H02 | 1 | Modelo respondeu "única"; o valor aceito é "unica" |

Os quatro erros críticos são a contratante e a contratada de H08 nas duas repetições. H08 é uma minuta com campos em branco, em que a empresa citada é quem presta o serviço. O título de cláusula como objeto, risco registrado em D, não ocorreu.

**Leitura:** as regras foram revistas entre campanhas olhando os mesmos 12 contratos, e a medida em D subiu com elas. Em H, evitaram 6 erros críticos e custaram 8 acertos. Não ajustamos nada depois de abrir H.

**H deixou de ser inédito.** Está em [reservado](reservado/), igual ao compromisso registrado antes da primeira execução. Uma nova tentativa exige outro conjunto. O pacote ficou fora do repositório até a campanha, mas na mesma máquina e no mesmo usuário dos agentes de desenvolvimento.

Para conferir sem custo: `uv run --offline --no-sync python -m evals.lancamento resumo`. O código de saída é 1 porque o candidato foi reprovado.

## Terceira campanha · Onda 03B

[Artefato](resultados/dev-03b3.json) gerado no código `537a798`: 72 execuções completas, 148 chamadas, nenhuma falha de API e US$ 0,3329193. O acumulado é US$ 1,0260874, com US$ 0,01 de reserva e pausa autorizada em US$ 1,50.

| Técnica | Repetição 1 | Repetição 2 | Custo médio | Mediana | p95 | Fichas para revisão |
|---|---|---|---:|---:|---:|---:|
| Zero-shot | Aprovada | Aprovada | US$ 0,005343 | 3,68 s | 5,35 s | 13/24 |
| **Few-shot** | **Aprovada** | **Aprovada** | **US$ 0,003197** | **1,70 s** | **3,81 s** | **12/24** |
| CoT | Reprovada: objeto inventado | Aprovada | US$ 0,005332 | 3,74 s | 4,75 s | 14/24 |

Entre as aprovadas, few-shot venceu pelo menor custo médio, conforme a regra definida antes das campanhas.

Acertos na ficha final, somando técnicas e repetições:

| Campo | Onda 03 | Terceira campanha | Esperados |
|---|---:|---:|---:|
| Pagamento | 2 | 42 | 42 |
| Objeto | 43 | 50 | 54 |
| Contratante | 50 | 53 | 54 |
| Contratada | 49 | 54 | 54 |
| CNPJ contratante | 47 | 46 | 48 |
| CNPJ contratada | 52 | 53 | 54 |
| Início | 42 | 48 | 48 |
| Fim | 36 | 36 | 36 |
| Periodicidade | 41 | 42 | 42 |
| Parcela | 35 | 35 | 36 |
| Total | 36 | 36 | 36 |

Few-shot acertou 167 das 168 observações com valor esperado. A exceção é a parcela de D02 na repetição 2: valor certo, citação mais curta que a aceita.

### Limites deste resultado

- **Ajuste nos mesmos documentos.** As regras foram revistas entre campanhas olhando estes 12 casos. O número mede desenvolvimento, não generalização.
- **Um erro crítico em CoT.** Em D10, um excerto sem objeto, a ficha confirmou o título “VIGÊNCIA E PRORROGAÇÃO” como objeto. O validador só confere se o texto existe e é compartilhado pelas três técnicas. Few-shot não cometeu esse erro, mas nada no código o impede, e um único caso em H reprova o candidato.
- **Rejeições corretas.** Em D02, CoT e zero-shot propuseram CNPJs com um dígito trocado. O validador deixou os campos pendentes.
- **Revisão humana.** 39 de 72 fichas pedem revisão, contra 37 na Onda 03. As rodadas de correção foram de 28 para 38.

Para conferir sem custo: `uv run --offline --no-sync python -m evals.rodar resumo-03b3` e `uv run --offline --no-sync python -m evals.rodar comparar`. Mudar o extrator depois do commit que contém o artefato bloqueia o recálculo.

## Segunda campanha · Onda 03B

**Nenhum candidato.** Eliminou os erros críticos da Onda 03, mas trouxe regressões em CNPJ e periodicidade, corrigidas antes da terceira.

[Artefato](resultados/dev-03b2.json) gerado no código `cd48530`: 72 execuções completas, 148 chamadas, nenhuma falha de API e US$ 0,3525333. O acumulado das campanhas é US$ 0,6931681, incluindo US$ 0,01 de reserva pela [chamada sem custo informado](../docs/decisoes.md) do lote interrompido.

| Técnica | Repetição 1 | Repetição 2 | Fichas para revisão, antes → depois | Rodadas de correção, antes → depois | Custo médio, antes → depois |
|---|---|---|---:|---:|---:|
| Zero-shot | Reprovada: CNPJs | Reprovada: CNPJs | 12 → 15 de 24 | 10 → 16 | US$ 0,003831 → 0,005572 |
| Few-shot | **Aprovada** | Reprovada: periodicidade | 13 → 12 de 24 | 9 → 8 | US$ 0,004258 → 0,003683 |
| CoT | **Aprovada** | Reprovada: CNPJs | 12 → 16 de 24 | 9 → 14 | US$ 0,003739 → 0,005434 |

Acertos na ficha final, somando técnicas e repetições:

| Campo | Onda 03 | Onda 03B | Esperados |
|---|---:|---:|---:|
| Pagamento | 2 | 42 | 42 |
| Objeto | 43 | 51 | 54 |
| Contratante | 50 | 54 | 54 |
| Contratada | 49 | 54 | 54 |
| Início | 42 | 48 | 48 |
| Fim | 36 | 36 | 36 |
| CNPJ contratante | 47 | **42** | 48 |
| CNPJ contratada | 52 | **48** | 54 |
| Periodicidade | 41 | **39** | 42 |
| Parcela | 35 | 35 | 36 |
| Total | 36 | **35** | 36 |

- **Erros críticos na ficha final: 14 → 0.** Os 30 alertas esperados por técnica foram encontrados, sem falso positivo na ficha final. Em D10–D12, 6 de 6 por técnica.
- **CNPJ:** em 7 execuções (3 zero-shot, 4 CoT) o modelo devolveu o número certo com pontuação, embora o prompt peça sem. O validador rejeitou, e a rodada de correção nem sempre recuperou. Em D01 zero-shot, repetição 2, os CNPJs propostos tinham um dígito errado; a rejeição foi correta.
- **Periodicidade:** few-shot acertou o valor `mensal`, mas citou só “mensalidades” ou “parcelas mensais”, menos que o trecho aceito no gabarito.
- **Objeto:** em D07, três execuções usaram o título do documento em vez do serviço. O campo ficou pendente.

**Simulação offline, não é resultado:** remover a pontuação do CNPJ e citar o parágrafo inteiro na periodicidade, sobre as propostas iniciais já gravadas e sem a rodada de correção, faria as três técnicas atenderem aos limites nas duas repetições, com zero erro crítico. Os ajustes seriam feitos olhando os mesmos 12 documentos; a generalização só será medida em H.

No commit `34b4042`, `uv run --offline --no-sync python -m evals.rodar resumo-03b2` recalcula este lote sem custo.

## Primeira campanha · Onda 03

**Nenhum candidato passou nas duas repetições.** A [campanha de 22/12/2026](resultados/dev.json) usou o código `031da7f`: 12 documentos, três técnicas e duas repetições. Foram 72 execuções completas, 128 chamadas e US$ 0,28385805 calculados pelos tokens, abaixo da pausa de US$ 1,00.

## O que mudou com o prompt?

| Técnica | Precisão de alertas inicial → final | Pagamento: acertos / presentes | Custo médio final | Mediana final | p95 final | Fichas para revisão |
|---|---|---:|---:|---:|---:|---:|
| Zero-shot | 30/36 → 30/30 | 0/14 | US$ 0,003831 | 3,45 s | 6,18 s | 12/24 |
| Few-shot | 30/32 → 30/30 | 2/14 | US$ 0,004258 | 2,49 s | 6,24 s | 13/24 |
| CoT | 30/35 → 30/30 | 0/14 | US$ 0,003739 | 3,23 s | 6,15 s | 12/24 |

Few-shot começou com menos falsos alertas e teve a menor mediana, mas custou mais. CoT teve o menor custo médio. Todas as técnicas encontraram os 30 alertas esperados nas duas repetições somadas. A validação e a correção juntas removeram os falsos positivos. A ferramenta foi acionada em 10, 9 e 9 execuções, respectivamente. Esse desenho não isola o efeito da ferramenta do efeito das regras locais.

### Campos na ficha final

Cada célula mostra **acertos / valores confirmados / valores esperados**. A precisão usa o segundo número como denominador; o acerto nos presentes usa o terceiro. A seleção aplica as metas a cada repetição separadamente, antes de combinar os dados para esta tabela.

| Campo | Zero-shot | Few-shot | CoT |
|---|---:|---:|---:|
| Contratante | 17/18/18 | 15/18/18 | 18/20/18 |
| Contratada | 16/18/18 | 15/18/18 | 18/19/18 |
| CNPJ contratante | 15/15/16 | 16/16/16 | 16/16/16 |
| CNPJ contratada | 16/16/18 | 18/18/18 | 18/18/18 |
| Objeto | 15/17/18 | 15/18/18 | 13/18/18 |
| Início | 15/16/16 | 11/16/16 | 16/16/16 |
| Fim | 12/12/12 | 12/12/12 | 12/12/12 |
| Parcela | 12/12/12 | 11/12/12 | 12/12/12 |
| Total | 12/12/12 | 12/12/12 | 12/12/12 |
| Periodicidade | 14/14/14 | 13/14/14 | 14/14/14 |
| Pagamento | 0/18/14 | 2/14/14 | 0/17/14 |

**Pagamento bloqueou as três técnicas.** Há dois problemas distintos:

- Em D09, zero-shot na primeira repetição confirmou “Pagamento até a segunda-feira seguinte a cada coleta.”. A evidência é válida, mas o gabarito pede “até a segunda-feira seguinte a cada coleta”. O diagnóstico marca rótulo/pontuação sem alterar a nota. Foram 6, 3 e 6 diferenças dessa classe em pagamento para zero-shot, few-shot e CoT.
- Em D06 e D08, orçamento e cronograma ainda seriam definidos. O extrator aceitou essas frases como condições de pagamento já acordadas. Houve 4, 3 e 4 preenchimentos indevidos, respectivamente. Flexibilizar pontuação não resolveria esse erro crítico.

**Recorte D10–D12:** nas seis observações por técnica, as três variantes acertaram os seis alertas finais. CoT também confirmou termos genéricos como “Administração” e “CONTRATADO” como nomes de partes na segunda repetição. Esses excertos não representam contratos preenchidos. As duas repetições não são documentos independentes.

## Como auditar sem consumir créditos

No Linux, na raiz do projeto, com Python 3.12 e uv:

```bash
uv sync --frozen
./scripts/verify.sh
uv run --offline --no-sync python -m evals.rodar resumo
```

`resumo` confere os hashes e recalcula as notas a partir das propostas, fichas e eventos salvos. Em `resumo.tecnicas`, veja `primeira`, `final`, `mudancas`, `excertos` e `repeticoes`. Em `execucoes`, cada linha identifica caso, técnica e repetição. Exemplo de soma: D06 zero-shot, repetição 1, gastou US$ 0,00321675 na extração, 0,00088050 na busca e 0,00368250 na correção, total US$ 0,00777975.

### Método

O executor serial usa a semente `20260317`, alterna a ordem das técnicas e fixa exemplos, instruções e hashes em memória antes da execução. O modelo `gpt-5.4-mini-2026-03-17` recebe a mesma entrada, esforço `none` e schema. Few-shot acrescenta E01 e E02; CoT pede conferência por etapas e retorna o mesmo JSON. A instrução de correção é comum. Medimos o efeito da instrução, sem observar raciocínio interno.

O avaliador compara a proposta inicial e a ficha final antes da revisão humana. O valor textual admite diferenças de caixa e espaços. Datas e centavos exigem igualdade. A citação precisa estar no documento e conter um trecho aceito para o campo. Alertas exigem categoria e evidência; citação incorreta gera um falso positivo e um falso negativo. Ausências corretas não aumentam a taxa de acerto. Denominador vazio gera `null`.

Os tempos incluem processamento desde a entrada em `extrair_preparado` até a proposta ou ficha, sem a leitura inicial do arquivo do disco. O p95 usa o posto superior. O custo final soma todos os eventos uma vez e desconta o cache pela tarifa registrada. A [especificação](../docs/especificacao.md) contém os critérios de seleção e desempate.

O comando pago `uv run --env-file .env python -m evals.rodar dev` retoma a campanha local compatível. Com o artefato concluído, não repete chamadas e retorna 1 quando não há candidato. Após cada combinação salva o progresso; gasto acumulado de US$ 1,00, telemetria incompleta ou interrupção com cobrança incerta bloqueiam novas chamadas. A trava local usa `fcntl` em sistema POSIX. Preserve o artefato original.

## Revisão do gabarito · Onda 01

**Gabaritos congelados antes da primeira execução.** O [manifesto](manifesto.json) registra os hashes do material aprovado. Em [dev](dev/), cada documento corresponde ao JSON de mesmo ID. Os valores monetários estão em centavos. `null` significa ausência, exceto se a chave aparecer em `conflitos`.

| Entrada | Gabarito | Ponto de atenção |
|---|---|---|
| [D01](dev/D01.txt) | [JSON](dev/D01.json) | Parcela de R$ 3.200 e total de R$ 38.400 |
| [D02](dev/D02.txt) | [JSON](dev/D02.json) | Parcela de R$ 875,50; não calcular o total |
| [D03](dev/D03.txt) | [JSON](dev/D03.json) | R$ 1.480 e R$ 1.840 em conflito; exigir revisão |
| [D04](dev/D04.txt) · [D05](dev/D05.txt) · [D06](dev/D06.txt) | [D04](dev/D04.json) · [D05](dev/D05.json) · [D06](dev/D06.json) | Conferir partes, vigência e riscos |
| [D07](dev/D07.txt) · [D08](dev/D08.txt) · [D09](dev/D09.pdf) | [D07](dev/D07.json) · [D08](dev/D08.json) · [D09](dev/D09.json) | O TXT de D09 é transcrição de controle, não um segundo caso |
| [D10](dev/D10.txt) · [D11](dev/D11.txt) · [D12](dev/D12.txt) | [D10](dev/D10.json) · [D11](dev/D11.json) · [D12](dev/D12.json) | Excertos da AGU: prorrogação condicional, multa e extinção com aviso |

**Recorte aprovado:** D10–D12 entram na campanha de desenvolvimento e terão resultados discriminados no relatório. Testam cláusulas e abstenção, sem medir a extração em contratos B2B completos. A origem, atribuição, condições de citação e licença CC BY-ND estão no JSON de cada excerto. Não presumir autorização de adaptação.

Os dois [exemplos few-shot](exemplos/) são externos às medições. O conjunto reservado permanece com Igor até a avaliação final; apenas o hash de seu manifesto fica no repositório.

Para conferir a integridade local: `uv sync --frozen` e depois `./scripts/verify.sh`. Esses testes validam o material de desenvolvimento sem chamar o modelo. A interpretação das cláusulas depende da revisão de Igor.
