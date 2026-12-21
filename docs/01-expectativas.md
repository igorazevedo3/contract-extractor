# Etapa 1 — Expectativas para o extrator de contratos

Entrevista com Igor em 21/12/2026. Etapa aprovada por Igor.

## O que o portfólio deve demonstrar

O leitor principal é o tech lead que avalia candidatos a AI Engineer ou Forward Deployed Engineer no Brasil. O README bilíngue (PT-BR e inglês) também deve permitir que um recrutador entenda o resultado rapidamente.

**Pergunta central:** em quais campos mudar a técnica de prompting melhora a extração o suficiente para justificar o custo e a latência?

O [Metric Investigator](https://github.com/igorazevedo3/metric-investigator) comparou um agente com uma chamada única. O [Customer Support](https://github.com/igorazevedo3/case-ai-customer-support) comparou estágios de maturidade. Aqui, o diferencial é comparar zero-shot, few-shot e chain of thought (CoT) nos mesmos contratos e usar um SDK diferente de LangChain/LangGraph. A aprendizagem inclui saídas estruturadas, chamadas de ferramentas e ReAct.

## O que a pessoa poderá conferir

Na demo web, quem revisa um contrato de prestação de serviços entre empresas poderá comparar o documento em PT-BR (PDF ou texto), os trechos destacados e o JSON validado. Campos de baixa confiança devem ficar visíveis para revisão humana.

| Grupo | O que extrair ou sinalizar |
| --- | --- |
| Partes | Contratante, contratada e respectivos CNPJs |
| Serviço | Objeto e vigência |
| Condições comerciais | Valor, periodicidade e condições de pagamento |
| Alertas | Multa, renovação automática e rescisão com aviso prévio, cada alerta acompanhado do trecho de origem |

Os exemplos e testes combinarão contratos sintéticos e minutas públicas de reutilização permitida, com variações de consultoria, desenvolvimento e manutenção. Excluir dados pessoais, material confidencial e contratos reais de clientes.

## Como decidir se está pronto

- Exigir acerto nos campos comerciais e detecção de riscos com evidência. Uma média alta não compensa falhas críticas. Na Etapa 4, definir quais falhas bloqueiam a publicação e fixar metas antes do código.
- Escrever os gabaritos antes da primeira execução. Separar casos de desenvolvimento e casos reservados para a avaliação final.
- Comparar precisão por campo, custo e latência das três técnicas. Analisar erros e publicar no README apenas números provenientes de execuções reais dos evals.
- Limitar o custo médio de LLM da solução publicada a **US$ 0,05 por contrato**, incluindo novas tentativas. É um teto de orçamento, não um resultado medido.

## Prazo e aprovações

Meta: case completo publicado até **22/12/2026**, com **6 a 8 horas de Igor no total** entre 21 e 22/12 para decisões, revisão dos gabaritos, testes e merges.

Confiança no prazo: **baixa**. Curadoria dos contratos públicos, revisão dos gabaritos, evals e aprovações podem exigir mais tempo. A publicação depende dos critérios de lançamento mesmo se o prazo apertar.

Cada etapa exige aprovação explícita de Igor. Na construção, cada onda terá branch e PR próprias, critérios de aceite prévios, testes, CI verde, explicação do código e roteiro de teste manual. Igor faz os merges. Decisões e falhas serão registradas em `docs/decisoes.md`.
