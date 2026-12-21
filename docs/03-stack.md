# Etapa 3 — Tecnologias para o fluxo B

Stack aprovada por Igor. [Ver o fluxo atualizado em Mermaid](03-fluxo.md). Fontes oficiais consultadas em 21/12/2026. Os links abaixo documentam as opções; a escolha considera o prazo e a comparação de prompts. As versões das bibliotecas serão fixadas após verificar compatibilidade na construção.

## 1. SDK: OpenAI Python direto, com Responses API

| Opção | Ganho | Custo ou risco |
| --- | --- | --- |
| **[SDK direto](https://developers.openai.com/api/docs/guides/structured-outputs)** | `responses.parse` usa o modelo Pydantic e deixa visível cada chamada | Precisamos controlar o ciclo de ferramentas, erros e limites |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Ciclo de agente e rastreamento prontos | Precisamos ajustar o ciclo ao limite de uma rodada e separar as medições |
| [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) | Agente com ferramentas e permissões configuráveis | Inclui o ambiente de execução do Claude Code e exige outro provedor |

**Por que direto:** o código controla a primeira extração e as checagens. Só quando há divergência, o modelo pode [chamar uma função](https://developers.openai.com/api/docs/guides/function-calling) local permitida. O código valida os argumentos, executa a busca no contrato e devolve o resultado. O modelo propõe uma correção estruturada sem novas ferramentas. Uma rodada pode envolver várias chamadas faturadas.

## 2. Modelo: GPT-5.4 mini com versão fixa

| Opção | US$ por milhão de tokens de entrada / saída, sem cache | Decisão |
| --- | ---: | --- |
| **[GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)** | 0,75 / 4,50 | `gpt-5.4-mini-2026-03-17`. Suporta saídas estruturadas e ferramentas. Menor custo entre os dois. |
| [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) | 2,50 / 15,00 | Candidato se o mini falhar nos casos de desenvolvimento; ganho em PT-BR desconhecido. |

**Simulação para orçamento:** se todas as chamadas somarem 10 mil tokens de entrada e 2 mil de saída, o mini custa US$ 0,0165 e o outro US$ 0,055. O segundo já supera o teto médio de US$ 0,05 nesse cenário. O custo real depende dos contratos, exemplos e correções. Confirmar acesso ao modelo na conta antes dos evals.

Manter o mesmo modelo e `reasoning.effort=none` nas três variantes. Na variante CoT, pedir ao modelo que confira por etapas a relação entre evidências e campos antes de devolver o mesmo JSON. Medimos o efeito dessa instrução, sem inferir o processo interno do modelo. Se o modelo mudar, repetir a comparação completa.

## 3. PDF: pypdf

**[pypdf](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)** recupera texto por página. Permite mostrar a evidência no texto extraído e indicar a página de origem. [pdfplumber](https://github.com/jsvine/pdfplumber) oferece coordenadas e extração de tabelas, úteis se a ordem de leitura causar erros, mas exige mais tratamento de layout.

Proposta: aceitar texto e PDFs com camada textual. Se houver páginas aparentemente ilegíveis, sinalizar a limitação em vez de tratar a extração como completa. PDFs somente em imagem exigiriam OCR, com custo adicional de implementação e risco de trocar dígitos.

## 4. Validação: Pydantic e regras locais

**[Pydantic](https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md)** permite compartilhar tipos entre SDK e aplicação. A alternativa, manter JSON Schema manual e verificações separadas em Python, reduz o acoplamento ao SDK, mas exige sincronizar duas definições.

Separar formato e conteúdo. O formato recebe valores ausentes explicitamente. Regras locais conferem CNPJs, datas, valores e trechos, devolvendo pendências por campo. Assim um CNPJ inconsistente não elimina o restante da ficha.

## 5. Rastreamento: eventos JSON por execução

**[Logging do Python](https://docs.python.org/3/library/logging.html)** com identificador de execução e de etapa permite reconstruir as chamadas sem serviço externo. Registrar modelo, variante, versão do prompt, duração, tokens, custo, ferramenta e resultado da validação. Excluir conteúdo do contrato e chaves. [Langfuse](https://langfuse.com/docs/observability/overview) facilita navegar visualmente pelas chamadas, mas acrescenta configuração e um destino para os dados.

## 6. Evals: pytest e avaliadores em Python

**[pytest parametrizado](https://github.com/pytest-dev/pytest/blob/main/doc/en/how-to/parametrize.rst)** permite repetir as mesmas verificações para cada contrato e prompt. Precisamos escrever a agregação dos resultados. [Promptfoo](https://www.promptfoo.dev/docs/intro/) oferece matrizes de prompts e relatórios prontos, mas exige integrar o fluxo Python para enxergar as duas medições.

Usar avaliadores determinísticos para comparar valores normalizados, categorias de risco e evidências com o gabarito. Guardar resultados antes e depois da correção, sem intervenção humana. CI com respostas simuladas; avaliações reais em execução explícita, com custo e latência por variante.

## 7. Demo: Streamlit

**[Streamlit](https://docs.streamlit.io/develop/api-reference/layout/st.columns)** mostra o texto com trechos destacados ao lado dos campos, alertas e JSON. A mesma aplicação Python permite revisar pendências. Em troca, há menos liberdade visual que numa interface React com API própria, que exigiria manter duas aplicações.

## 8. Publicação: Streamlit Community Cloud

**[Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)** publica a aplicação a partir do GitHub com pouca configuração. [Render](https://render.com/docs/web-services) oferece mais controle sobre o serviço e o processo de inicialização, com mais configuração operacional.

Proponho uma demo pública interativa com contratos selecionados e resultados identificados como gravações de execuções reais. O visitante pode conferir e revisar os campos. Isso evita receber documentos de clientes e expor chamadas pagas. No clone, PDF e texto rodam ao vivo com chave própria, usando apenas material público ou sintético. A desvantagem é que o visitante precisa clonar para testar novos contratos.

**Confiança alta** na compatibilidade documental das capacidades centrais. **Moderada** no atendimento ao orçamento e na qualidade em PT-BR até termos medições reais.
