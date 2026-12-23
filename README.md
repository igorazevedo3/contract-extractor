# Extrator de contratos B2B em PT-BR

[Abrir a demo](https://contract-extractor-v1.streamlit.app/) · [English](README.en.md)

Lê um contrato de serviços e devolve 11 campos e 3 alertas, cada um com a frase que o comprova. É um experimento de engenharia de IA: compara três formas de escrever o prompt e mede quanto regras em código corrigem o modelo.

**Resultado: reprovado no teste final.** O extrator acertou 99% dos campos nos contratos usados para ajustá-lo e 85% em contratos inéditos. Pelos critérios definidos antes das campanhas, não está pronto para uso real.

## O que os números mostram

| Técnica | Campos, desenvolvimento | Campos, inéditos | Alertas, inéditos | Erros críticos, inéditos | Fichas para revisão, inéditos | Custo por contrato |
|---|---:|---:|---:|---:|---:|---:|
| Zero-shot | 165/168 | 102/124 | 16/18 | 7 | 12/16 | US$ 0,0066 |
| **Few-shot** | **167/168** | **106/124** | **16/18** | **4** | **13/16** | **US$ 0,0057** |
| CoT | 163/168 | 104/124 | 16/18 | 10 | 12/16 | US$ 0,0065 |

São 12 contratos de desenvolvimento e 8 inéditos, cada um lido duas vezes por técnica. Few-shot foi escolhido antes de abrir os inéditos. Erro crítico é parte, CNPJ, data ou valor errado confirmado, ou preenchimento onde não havia informação. O limite era zero.

## Por que reprovou

**As regras de validação ficaram presas às redações dos contratos de desenvolvimento.** Nos inéditos, o modelo sozinho acertou 114 de 124 campos. Depois das regras, restaram 106.

- **Respostas certas recusadas.** Em pagamento, o modelo acertou os 8 casos perdidos, mas a regra não reconheceu redações como "contra apresentação do relatório final". O mesmo ocorreu com "perfazendo R$ 18.000,00" e "deverá avisar".
- **Erros graves evitados, mas não todos.** As regras reduziram os erros críticos de 10 para 4. Os quatro vieram de uma minuta com campos em branco: "Clique ou toque aqui para inserir o texto" foi aceito como nome de empresa.

A lição: regras escritas olhando os mesmos exemplos que medem o resultado inflam o resultado. Sem o conjunto reservado, este projeto anunciaria 99%.

## Experimente

A [demo](https://contract-extractor-v1.streamlit.app/) é uma conversa guiada sobre quatro contratos fictícios, com leituras gravadas. Não precisa de chave nem tem custo. Para rodar no seu computador:

```bash
uv sync --project demo --frozen
uv run --project demo --frozen streamlit run demo/app.py
```

O **Modo técnico** mostra a comparação de prompts, as etapas, as regras e o JSON. Para ler um contrato próprio, com a sua chave da OpenAI, veja o [modo local](docs/04-tela.md#dois-modos). Use só contratos públicos ou fictícios.

## Como funciona

1. O modelo propõe valores e cita trechos do contrato.
2. Regras em código conferem se o trecho existe e sustenta o valor, além de CNPJ, datas e somas.
3. Se algo não fecha, há uma única rodada de busca e correção.
4. O que continua em dúvida vai para uma pessoa, em vez de ser completado.

O modelo é o `gpt-5.4-mini-2026-03-17`. Detalhes na [especificação](docs/especificacao.md) e nas [decisões](docs/decisoes.md).

## Como conferir

Sem chave e sem custo, a partir das respostas gravadas:

```bash
uv sync --frozen
uv sync --project demo --frozen
./scripts/verify.sh
uv run --offline --no-sync python -m evals.rodar resumo-03b3
uv run --offline --no-sync python -m evals.lancamento resumo
```

O último comando termina com código 1 porque o candidato foi reprovado. O [relatório de avaliação](evals/README.md) traz os resultados por campo e as campanhas anteriores.

## Limitações

- A amostra é pequena, e as duas leituras do mesmo contrato não são independentes. Onde só três ou quatro contratos trazem um campo, um erro já fica abaixo do limite de 80%.
- Seis dos oito contratos inéditos são sintéticos. Os outros dois são trechos de minutas públicas com campos em branco.
- Os contratos inéditos ficaram fora do repositório até o teste, mas na mesma máquina do desenvolvimento. O isolamento foi por regra, não por bloqueio de acesso.
- Agora que foram abertos, não servem para um novo teste final.
- Não há OCR, e a saída não é parecer jurídico.

## Licença

Código sob [MIT](LICENSE). Os trechos públicos em `evals/dev` (D10 a D12) e `evals/reservado` (H07 e H08) mantêm as condições de origem, descritas no JSON de cada um.
