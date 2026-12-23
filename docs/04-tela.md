# Onda 04 — tela da demo

**Aprovada por Igor em 23/12/2026**, a partir de um protótipo navegável. É uma conversa guiada, com o contrato ao lado.

## Para quem

Recrutador, gestor ou fundador, sem conhecimento técnico, em uma visita de um ou dois minutos. Quem é técnico liga o **Modo técnico**, desligado por padrão.

## Como funciona

1. A pessoa escolhe um contrato pela situação, sem ver códigos internos.
2. O assistente resume quem, o quê, prazo e valor. **Onde está** marca a frase no contrato.
3. Se há preços em conflito, ele pergunta qual vale e mostra a frase de cada um. "Ainda não sei" deixa em aberto.
4. Perguntas prontas cobrem riscos, custo, prazo, confiança e resumo. Não há campo de conversa livre: a IA só é chamada para ler um contrato novo.
5. **Corrigir algo** pede a frase do contrato e o valor. As regras do extrator decidem: sem apoio na frase, a correção é recusada com o motivo.
6. **Desfazer alterações** volta à leitura original. A gravação nunca muda.

O modo técnico acrescenta comparação de prompts, etapas com custo e tempo, regras de validação e JSON.

## Dois modos

| | Demo pública | Modo local |
|---|---|---|
| Como abre | Padrão | Só com `DEMO_LOCAL=1` |
| Entrada | Exemplos gravados, texto colado ou PDF de até 5 MB | Exemplos, texto colado ou PDF de até 10 MB |
| Chamadas à OpenAI | Só para ler um contrato novo, com a chave digitada pelo visitante. Nunca com a chave do ambiente | Uma extração por clique, com a chave do ambiente |
| Custo | Zero nos exemplos. Cerca de US$ 0,006 por contrato novo, na conta do visitante | Cerca de US$ 0,006 por contrato, exibido na conversa |

```bash
uv sync --project demo --frozen
uv run --project demo --frozen streamlit run demo/app.py
DEMO_LOCAL=1 uv run --project demo --frozen --env-file .env streamlit run demo/app.py --server.address 127.0.0.1
```

O primeiro comando prepara o ambiente, o segundo abre a demo pública e o terceiro abre o modo local. Nele, mantenha `--server.address 127.0.0.1`: sem isso, quem alcançar a porta pela rede pode gastar a sua chave.

## Endereços

| Endereço | O que abre |
|---|---|
| `/?lang=pt` e `/?lang=en` | Apresentação do case |
| `/demo` | Leitor de contratos |
| `/demo?exemplo=D03` | Um dos quatro exemplos, já aberto |
| `/demo?exemplo=D03&tecnico=1` | O mesmo, com o modo técnico ligado |
| `/demo?chave=1` | O campo para ler um contrato novo, já aberto |

## Exemplos

| Caso | Na tela | O que mostra |
|---|---|---|
| D03 | Dois preços no mesmo contrato | Conflito que só uma pessoa resolve |
| D01 | Um contrato sem dúvidas | Ficha completa, distingue parcela de total |
| D06 | Preço que ainda não existe | O extrator se abstém em vez de supor |
| D09 | PDF com três riscos | Multa, renovação automática e rescisão com aviso |

Todos são sintéticos. D10–D12 ficam fora por serem citações da AGU com restrição de adaptação. As leituras vêm da [campanha já registrada](../evals/resultados/dev-03b3.json), few-shot, repetição 1, com o hash conferido ao abrir.

## Limites conhecidos

- A correção cobre os 11 campos. Uma dúvida sobre risco aparece na conversa, mas não pode ser resolvida na tela.
- Dois preços conflitantes dentro do mesmo parágrafo continuam em dúvida, porque a regra confere o parágrafo inteiro.
- No celular, o contrato fica abaixo da conversa.
