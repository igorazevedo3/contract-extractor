# Onda 04 — esboço da tela

**Proposta para aprovação de Igor, anterior ao código.** O exemplo é D03: o contrato traz dois preços mensais em conflito.

```text
┌────────────────────────────────────────────────────────────────────────────────┐
│ Extrator de contratos                                                          │
│ Resultado gravado de uma execução real. Nenhuma chamada à IA é feita aqui.     │
│ Exemplo: [ D03 · Serviços de rede, preço em conflito ▾ ]   [Restaurar exemplo] │
│ ⚠ Revisar · 1 pendência                                                        │
├───────────────────────────────────────┬────────────────────────────────────────┤
│ CONTRATO                              │ FICHA                                  │
│                                       │                                        │
│ ¶2  Quadro comercial                  │ Pendências                             │
│ Tomadora: Cerâmica Lago de Giz...     │ ┌────────────────────────────────────┐ │
│ Mensalidade integral por todos os     │ │ Valor da parcela                   │ │
│ enlaces: ▓R$ 1.480,00▓                │ │ Conflito entre preços explícitos   │ │
│                                       │ │ ( ) R$ 1.480,00 · ¶2               │ │
│ ¶4  II. Durante toda a vigência, o    │ │ ( ) R$ 1.840,00 · ¶4               │ │
│ preço mensal integral por todos os    │ │ ( ) Outro valor, com trecho        │ │
│ enlaces é de ▓R$ 1.840,00▓            │ │ (•) Manter pendente                │ │
│                                       │ │ [Aplicar e revalidar]              │ │
│                                       │ └────────────────────────────────────┘ │
│                                       │ Confirmados                            │
│                                       │ Contratante  Cerâmica Lago de...   ¶2  │
│                                       │ Início       01/07/2026            ¶2  │
│                                       │ Pagamento    em 15 dias corridos.. ¶4  │
│                                       │ Não encontrados: valor total           │
│                                       │ Alertas: nenhum                        │
├───────────────────────────────────────┴────────────────────────────────────────┤
│ [Baixar JSON]     ▸ Ver JSON     ▸ Custo e tempo da execução gravada           │
└────────────────────────────────────────────────────────────────────────────────┘
```

## Como funciona

1. O visitante escolhe um exemplo. A tela abre na pendência, que é o que exige decisão.
2. Os trechos citados pela ficha aparecem marcados no contrato, com parágrafo ou página.
3. A pessoa escolhe um candidato, informa outro valor com trecho ou mantém a dúvida.
4. **Aplicar e revalidar** roda as mesmas regras do extrator. Valor sem apoio no trecho é recusado, com o motivo.
5. O JSON baixado traz a ficha revisada e lista o que a pessoa mudou. A gravação original não muda.

Campos confirmados também podem ser corrigidos, em um bloco recolhido.

## Dois modos

| | Demo pública | Modo local |
|---|---|---|
| Como abre | Padrão | Só com `DEMO_LOCAL=1` |
| Entrada | Quatro exemplos gravados | Exemplos, texto colado ou PDF |
| Chamadas à OpenAI | Nunca | Uma extração por clique, com few-shot e chave própria |
| Custo | Zero | Cerca de US$ 0,003 por contrato, exibido na tela |

## Exemplos propostos

| Caso | O que mostra |
|---|---|
| D01 | Ficha completa, distingue parcela de total |
| D03 | Conflito de preço que só uma pessoa resolve |
| D06 | Orçamento ainda por definir: o extrator se abstém |
| D09 | PDF, com os três tipos de alerta |

Todos são sintéticos. D10–D12 ficam fora por serem citações da AGU com restrição de adaptação. As fichas vêm da [campanha já registrada](../evals/resultados/dev-03b3.json), few-shot, repetição 1, sem novo gasto.
