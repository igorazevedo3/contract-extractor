# Etapa 2 — Quem decide o que conferir no contrato?

Igor aprovou a alternativa B.

**Recomendo B: fluxo fixo com ReAct só nas divergências.** Todo contrato passa pelas mesmas checagens. O modelo ganha autonomia para investigar um campo apenas quando uma regra aponta um problema. Assim podemos medir o efeito do prompt antes de qualquer correção.

Pense numa equipe de revisão. Em A, uma pessoa preenche a ficha e outra confere. Em B, a equipe devolve só os itens com problema para investigação. Em C, o próprio investigador escolhe por onde começar e o que conferir a seguir.

## A — Uma chamada com formato definido

```mermaid
flowchart TD
    I([PDF ou texto]) --> P[Preparar texto e preservar referências]
    P --> E[Modelo extrai campos, riscos e trechos de uma vez]
    E --> V[Validar estrutura e conferir CNPJ, datas, valores e trechos]
    V --> D{Há pendências?}
    D -->|Não| S([JSON validado])
    D -->|Sim| H[Revisão humana dos itens sinalizados]
    H --> F([JSON revalidado com eventuais pendências])
```

**Vantagem:** referência simples para medir cada prompt. **Limite:** mesmo um erro fácil de corrigir vai para a pessoa. Recomendo usar essa primeira passagem como base de comparação em B.

## B — Fluxo fixo com correção pontual (recomendado)

```mermaid
flowchart TD
    I([PDF ou texto]) --> P[Preparar texto e preservar páginas ou parágrafos]
    P --> L{Texto utilizável?}
    L -->|Não| X([Solicitar nova entrada])
    L -->|Sim| E[Modelo extrai campos, riscos e trechos]
    E --> M[Guardar primeira resposta para avaliação]
    M --> V[Validar estrutura, evidências, CNPJ, datas e valores]
    V --> D{Há pendências?}
    D -->|Não| S([JSON validado])
    D -->|Sim| Q{Há uma checagem útil e tentativa disponível?}
    Q -->|Sim| A[Modelo escolhe ferramenta e argumentos]
    A --> T[Código executa e devolve o resultado]
    T --> R[Modelo propõe correção com trecho ou mantém dúvida]
    R --> V
    Q -->|Não| H[Pessoa vê trecho e motivo, corrige ou deixa pendente]
    H --> F([JSON revalidado com eventuais pendências])
    classDef humano fill:#ffe3c2,stroke:#b65a00,color:#402300
    classDef modelo fill:#dfe6ff,stroke:#2b4acb,color:#16233a
    class H humano
    class E,A,R modelo
```

Azul: modelo. Laranja: pessoa. O código controla o fluxo. Proposta inicial: **uma rodada de correção por contrato**, com as pendências agrupadas. Se falhar, preservar o que passou nas checagens e destacar o restante.

**Exemplo sintético:** o contrato diz “12 parcelas mensais de R$ 2.000,00, total de R$ 24.000,00”. O modelo registra R$ 24.000,00 **por mês**. O número existe no texto, então uma busca literal sozinha não pega o erro.

1. A checagem compara parcelas e total explícitos e sinaliza a divergência.
2. O modelo pede à ferramenta de busca o trecho sobre parcelas. Escolher a ferramenta e informar o que buscar é *tool calling*.
3. Ao receber o trecho, o modelo pode corrigir a mensalidade para R$ 2.000,00. Escolher uma ação, observar o resultado e decidir o próximo passo é o ciclo *ReAct*.
4. O código confere de novo. Se um aditivo trouxer outro preço sem vigência clara, a pessoa vê os dois trechos e decide.

**Vantagem:** mostra o que a correção recuperou e quanto custou. **Limite:** se uma cláusula for omitida sem disparar uma regra, a correção não começa. Por isso os testes precisam medir também riscos omitidos.

## C — Agente ReAct conduz a leitura

```mermaid
flowchart TD
    I([PDF ou texto]) --> P[Preparar texto e preservar referências]
    P --> A{Modelo decide próximo passo}
    A -->|Investigar| T[Buscar cláusula ou checar CNPJ, datas e valores]
    T --> O[Observar resultado e atualizar extração]
    O --> B{Restam ações?}
    B -->|Sim| A
    B -->|Não| V[Validar estrutura, evidências e regras obrigatórias]
    A -->|Concluir| V
    V --> D{Há pendências?}
    D -->|Não| S([JSON validado])
    D -->|Sim| H[Revisão humana dos itens sinalizados]
    H --> F([JSON revalidado com eventuais pendências])
```

**Vantagem:** pode seguir referências entre contrato, anexos e aditivos. **Limite:** cada prompt pode mudar também o caminho da investigação. Fica mais difícil explicar se o ganho veio do prompt ou das buscas extras, e prever custo e latência.

## Quando chamar uma pessoa

Nos três desenhos, entrada ilegível pede novo arquivo ou texto. A revisão mostra o campo, a evidência disponível e o motivo da dúvida. A pessoa pode confirmar, corrigir ou manter a pendência. Toda alteração passa pelas mesmas regras; um valor ainda inválido fica fora dos campos confirmados.

| Sinal observável | Tratamento |
| --- | --- |
| CNPJ com dígitos inconsistentes | Conferir a transcrição. Não inventar dígitos nem presumir situação cadastral. |
| Fim anterior ao início ou valores conflitantes | Mostrar os trechos conflitantes. Comparar parcelas e total apenas quando a relação for explícita. |
| Campo preenchido ou alerta sem trecho localizável | Procurar suporte no original ou marcar como pendente. |
| Informação não encontrada | Deixar sem valor. Distinguir ausência de conflito e sinalizar lacunas críticas para revisão. |

Um JSON válido garante o formato. A fidelidade ao contrato precisa ser medida contra o gabarito.

## Como comparar os prompts em B

- Executar zero-shot, few-shot e CoT nos mesmos documentos, com o mesmo modelo, configurações, formato de saída e verificações. Os exemplos do few-shot ficam fora dos casos avaliados.
- **Primeira passagem:** medir precisão por campo, riscos detectados e omitidos, custo e latência. Contabilizar falhas de formato, sem descartar os casos difíceis.
- **Após correção automática:** repetir a medição antes da intervenção humana. Registrar erros corrigidos e introduzidos, pendências e custo acumulado, incluindo tentativas. O teto médio de US$ 0,05 vale para o fluxo publicado por contrato.
- Guardar intervenções humanas à parte. Avaliar as respostas e evidências, sem exigir a exposição do raciocínio interno do modelo.

**Confiança na recomendação: moderada.** B atende ao objetivo de aprendizado e mantém a comparação inicial controlada. O benefício da correção sobre A ainda precisa ser medido.
