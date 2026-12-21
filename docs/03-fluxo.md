# Extrator de contratos — fluxo B com a stack aprovada

O código confere todos os contratos. Se encontrar uma divergência, pode abrir **uma rodada de correção** com ferramentas. O que continuar incerto vai para revisão humana.

## Visão macro — do contrato à publicação

O Streamlit local e os evals usam **o mesmo extrator**. A demo pública começa mais adiante: abre uma ficha gravada e permite revisá-la sem chamar a OpenAI.

```mermaid
flowchart TD
    LOCAL([Streamlit local<br/>PDF ou texto]) --> P
    CASOS[Contratos de desenvolvimento<br/>ou reservados na avaliação final] --> EXP[Executor de evals<br/>Zero-shot, few-shot e CoT]
    EXP -->|Uma variante por execução| P

    subgraph MOTOR[Extrator compartilhado]
        P[Python e pypdf<br/>Preservar páginas e parágrafos] --> L[OpenAI Responses API · GPT-5.4 mini<br/>Campos, alertas e evidências]
        L --> V[Pydantic e regras locais<br/>CNPJ, datas, preços e trechos]
        V -->|Divergência verificável e rodada disponível| T[ReAct · uma rodada<br/>Modelo escolhe ferramenta, Python busca trecho]
        T -->|Modelo propõe correção| V
        V -->|Concluído ou sem nova tentativa| F[Ficha automática<br/>Completa ou com pendências]
    end

    F -->|Uso local| R[Revisão no Streamlit<br/>Conferir evidências e resolver pendências]
    R --> J([Revalidar e exportar JSON])

    L -.->|Primeira resposta| M
    F -.->|Resposta final antes da revisão| M
    LOG[Eventos JSON por execução<br/>Tokens, custo e latência] -.-> M
    G[Gabaritos da partição ativa] --> M[pytest e avaliadores<br/>Medir campos e riscos nos dois pontos]
    M --> D{Candidato aprovado em desenvolvimento<br/>e confirmado nos casos reservados?}
    D -->|Não| B([Bloquear lançamento])
    D -->|Sim| PUB[CI verde, teste e merge de Igor<br/>Publicar no Streamlit Community Cloud]
    F -->|Só exemplos de desenvolvimento| GR[Gravações de execuções reais]
    GR --> PUB
    PUB --> WEB([Visitante escolhe um exemplo])
    WEB -->|Abrir cópia da ficha gravada| R

    classDef modelo fill:#dfe6ff,stroke:#2b4acb,color:#16233a
    classDef pessoa fill:#ffe3c2,stroke:#b65a00,color:#402300
    classDef medida fill:#eee5ff,stroke:#7546ab,color:#311758
    classDef saida fill:#d5f5df,stroke:#238636,color:#16233a
    class L,T modelo
    class R,WEB pessoa
    class EXP,LOG,M,D medida
    class F,J saida
```

**Como ler:** azul envolve o modelo; laranja indica interação humana; roxo, avaliação; verde, resultados. As setas pontilhadas levam medições ao avaliador. O caminho dos evals acontece em campanhas separadas, não a cada uso local.

| Momento | O que passa de uma etapa para a próxima |
|---|---|
| Uso local | Uma técnica por contrato → ficha automática → revisão e JSON. Se o texto for ilegível, pedir nova entrada antes da chamada paga. |
| Desenvolvimento | Os 12 casos D passam pelas três técnicas. Selecionar entre as aprovadas e congelar o candidato. Sem aprovação, manter H fechado. |
| Avaliação final | Só então abrir os 8 casos H. Repetir a comparação sem trocar o candidato. Os gabaritos vão apenas ao avaliador. |
| Publicação | A demo recebe gravações de D. A pessoa revisa uma cópia; a edição não altera a gravação nem a nota. |

[Critérios de lançamento](especificacao.md) · [Plano por ondas](plano.md)

## Extração ao vivo · Streamlit local

```mermaid
flowchart TD
    I([PDF ou texto público ou sintético]) --> P[Preparar texto e preservar referências<br/>pypdf para PDF, sem OCR]
    P --> L{Texto legível?}
    L -->|Não| X([Pedir novo arquivo ou texto])
    L -->|Sim| E[GPT-5.4 mini via Responses API<br/>Extrair campos, riscos e trechos]
    E --> A[Guardar resposta inicial para os evals]
    A --> V[Pydantic valida a estrutura<br/>Python confere CNPJs, datas, valores e evidências]
    V --> D{Há pendências?}
    D -->|Não| S([JSON validado])
    D -->|Sim| Q{Há ferramenta útil e<br/>rodada disponível?}
    Q -->|Sim| T[GPT-5.4 mini escolhe ferramenta e argumentos]
    T --> F[Python valida argumentos e<br/>busca evidências no contrato]
    F --> R[GPT-5.4 mini propõe correção<br/>ou mantém a dúvida]
    R -->|Revalidar sem nova rodada| V
    Q -->|Não| H[Pessoa revisa campo, motivo e trecho no Streamlit]
    H --> C[Python e Pydantic revalidam alterações]
    C --> O([JSON com pendências restantes sinalizadas])
    classDef modelo fill:#dfe6ff,stroke:#2b4acb,color:#16233a
    classDef pessoa fill:#ffe3c2,stroke:#b65a00,color:#402300
    classDef saida fill:#d5f5df,stroke:#238636,color:#16233a
    class E,T,R modelo
    class H pessoa
    class S,O saida
```

**Azul:** chamadas ao modelo pelo SDK Python da OpenAI. **Laranja:** revisão humana. **Verde:** resultado. O ciclo entre a escolha da ferramenta e a revalidação é o ReAct.

## Demo pública · Streamlit Community Cloud

```mermaid
flowchart LR
    A[Escolher contrato] --> B[Abrir resultado gravado<br/>de execução real]
    B --> C[Conferir campos e trechos<br/>lado a lado]
    C --> D[Revisar pendências] --> E[Revalidar e exibir JSON]
```

O visitante trabalha com exemplos selecionados. A revisão é interativa e dispensa chamadas pagas ao modelo.

## Onde medimos o efeito do prompt

```mermaid
flowchart LR
    G[Mesmo contrato e modelo] --> Z[Zero-shot]
    G --> F[Few-shot]
    G --> C[CoT]
    Z --> A[Medir primeira resposta]
    F --> A
    C --> A
    A --> B[Validar e corrigir<br/>se necessário]
    B --> D[Medir resultado automático<br/>antes da revisão humana]
```

O pytest compara cada variante com o gabarito nos dois pontos. Os eventos JSON registram etapa, ferramenta, tokens, custo e duração, sem incluir o texto do contrato. Assim dá para distinguir o que o prompt acertou de primeira do que a correção recuperou.

[Alternativas de desenho](02-desenho.md) · [Decisões de tecnologia](03-stack.md)
