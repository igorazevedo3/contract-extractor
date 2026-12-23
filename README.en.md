# B2B contract extractor for Brazilian Portuguese

[Open the demo](https://contract-extractor-v1.streamlit.app/) · [Português](README.md)

Reads a service contract and returns 11 fields and 3 alerts, each with the sentence that supports it. It is an AI engineering experiment: it compares three ways of writing the prompt and measures how much rules in code correct the model.

**Result: it failed the final test.** The extractor got 99% of fields right on the contracts used to tune it, and 85% on unseen contracts. By the criteria set before the campaigns, it is not ready for real use.

## What the numbers show

| Technique | Fields, development | Fields, unseen | Alerts, unseen | Critical errors, unseen | Records sent to review, unseen | Cost per contract |
|---|---:|---:|---:|---:|---:|---:|
| Zero-shot | 165/168 | 102/124 | 16/18 | 7 | 12/16 | US$ 0.0066 |
| **Few-shot** | **167/168** | **106/124** | **16/18** | **4** | **13/16** | **US$ 0.0057** |
| CoT | 163/168 | 104/124 | 16/18 | 10 | 12/16 | US$ 0.0065 |

There are 12 development contracts and 8 unseen ones, each read twice per technique. Few-shot was chosen before the unseen set was opened. A critical error is a wrong party, tax ID (CNPJ), date or amount that was confirmed, or a value filled in where the contract had none. The limit was zero.

## Why it failed

**The validation rules were tied to the wording of the development contracts.** On unseen contracts, the model alone got 114 of 124 fields right. After the rules, 106 were left.

- **Correct answers rejected.** For payment terms, the model was right in all 8 lost cases, but the rule did not recognise wording such as "contra apresentação do relatório final" (on delivery of the final report). The same happened with "perfazendo R$ 18.000,00" (totalling R$ 18,000.00) and "deverá avisar" (must give notice).
- **Serious errors prevented, but not all.** The rules cut critical errors from 10 to 4. All four came from a template with blank fields: "Clique ou toque aqui para inserir o texto" (click or tap here to enter text) was accepted as a company name.

The lesson: rules written while looking at the same examples that measure the result inflate the result. Without the held-out set, this project would be claiming 99%.

## Try it

The [demo](https://contract-extractor-v1.streamlit.app/) is a guided conversation about four fictional contracts, using recorded readings. It needs no key and costs nothing. The interface is in Portuguese. To run it on your computer:

```bash
uv sync --project demo --frozen
uv run --project demo --frozen streamlit run demo/app.py
```

**Modo técnico** (technical mode) shows the prompt comparison, steps, rules and JSON. To read your own contract with your OpenAI key, see [local mode](docs/04-tela.md#dois-modos) (in Portuguese). Use only public or fictional contracts.

## How it works

1. The model proposes values and quotes passages from the contract.
2. Rules in code check that the passage exists and supports the value, and also check tax IDs, dates and sums.
3. If something does not add up, there is a single round of search and correction.
4. Whatever is still in doubt goes to a person instead of being filled in.

The model is `gpt-5.4-mini-2026-03-17`. Details are in the [specification](docs/especificacao.md) and the [decision log](docs/decisoes.md), both in Portuguese.

## Check it yourself

No key and no cost, using the recorded responses:

```bash
uv sync --frozen
uv sync --project demo --frozen
./scripts/verify.sh
uv run --offline --no-sync python -m evals.rodar resumo-03b3
uv run --offline --no-sync python -m evals.lancamento resumo
```

The last command exits with code 1 because the candidate failed. The [evaluation report](evals/README.md), in Portuguese, has per-field results and the earlier campaigns.

## Limitations

- The sample is small, and two readings of the same contract are not independent. Where only three or four contracts contain a field, one error is already below the 80% limit.
- Six of the eight unseen contracts are synthetic. The other two are excerpts from public templates with blank fields.
- The unseen contracts stayed outside the repository until the test, but on the same machine used for development. They were isolated by rule, not by access control.
- Now that they have been opened, they cannot serve as a new final test.
- There is no OCR, and the output is not legal advice.

## License

Code under [MIT](LICENSE). The public excerpts in `evals/dev` (D10 to D12) and `evals/reservado` (H07 and H08) keep their original terms, described in each JSON file.
