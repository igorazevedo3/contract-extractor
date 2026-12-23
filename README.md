# B2B contract extractor for Brazilian Portuguese

[Leia em português](README.pt.md) · **[See the case](https://contract-extractor-v1.streamlit.app/?lang=en)** · [Open the demo](https://contract-extractor-v1.streamlit.app/demo)

**Reads a service contract and returns 11 fields and 3 alerts, each with the sentence that supports it. When the text leaves a doubt, a person decides.** It is an AI engineering experiment: it compares three ways of writing the prompt and measures how much rules in code correct the model.

**Result: it failed the final test.** The extractor got 99% of fields right on the contracts used to tune it, and 85% on unseen contracts. By the criteria set before the campaigns, it is not ready for real use.

| You want to | Start here |
|---|---|
| See the value, no code | [Case page](https://contract-extractor-v1.streamlit.app/?lang=en), then the [contract with two prices](https://contract-extractor-v1.streamlit.app/demo?exemplo=D03) |
| Review the engineering | [Technical mode](https://contract-extractor-v1.streamlit.app/demo?exemplo=D03&tecnico=1), [rules that check the LLM](extrator/validacao.py), [evals](evals/README.md) and [decisions](docs/decisoes.md) |
| Read your own contract | [Demo with your OpenAI key](https://contract-extractor-v1.streamlit.app/demo?chave=1). [What happens to the key](#your-openai-key) |
| Clone and adapt | [Run it on your machine](#run-it-on-your-machine), [extract other fields](#extract-other-fields) and [change the branding](#change-the-branding) |

The demo, the evaluation report and the docs are in Portuguese, like the contracts.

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

## Your OpenAI key

The demo examples are recorded: they need no key and cost nothing. To read your own contract, the demo uses your key. A reading costs about US$ 0.006, on your account, and long contracts cost more.

- **It is not stored.** The key and the contract stay in the memory of your session, on the demo server, and are gone when you reload the page. The key does not appear on screen, in the log or in the JSON. There are [tests](demo/test_demo.py) for this.
- **It is never swapped.** A reading with your key only uses your key. If it fails, no other key takes its place.
- **Create a key just for this,** with a [short expiry and a spending limit](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety), and revoke it afterwards. If you would rather not send a key to someone else's server, run the project on your machine.

Use only public or fictional contracts: the text goes to OpenAI.

## Run it on your machine

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/igorazevedo3/contract-extractor.git
cd contract-extractor
uv sync --project demo --frozen
uv run --project demo --frozen streamlit run demo/app.py
```

The case page opens at http://localhost:8501 and the demo at http://localhost:8501/demo. To use a key kept in `.env` instead of typing it, see [local mode](docs/04-tela.md#dois-modos).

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

## Extract other fields

Another type of contract needs code changes, not just a new file:

| What | Where |
|---|---|
| Fields and alerts | `extrator/schema.py` |
| Instructions and examples for the LLM | `extrator/pipeline.py`, `extrator/prompts.py` and `evals/exemplos/` |
| Rules that check each field | `extrator/validacao.py` and `extrator/precos.py`. This is the biggest change |
| Names, questions and examples in the demo | `demo/conversa.py` and `demo/revisao.py` |
| Contracts with known answers | `evals/dev/`. Without them, you cannot tell if it works |

The extractor is locked by hash, so that the published scores can be recalculated. If you change any file in `extrator/`, the tests that recalculate the campaigns fail. In your copy, that is expected: run your own evaluation and replace the results.

## Change the branding

| What | Where |
|---|---|
| Name, signature and links | `demo/marca.py` |
| Colors and fonts | `demo/.streamlit/config.toml`, the top of `demo/case.css` and the style in `demo/leitor.py` |
| Logo | `demo/logo-iamv.png` |
| Text on the case page | `demo/textos_case.py` |

## Limitations

- The sample is small, and two readings of the same contract are not independent. Where only three or four contracts contain a field, one error is already below the 80% limit.
- Six of the eight unseen contracts are synthetic. The other two are excerpts from public templates with blank fields.
- The unseen contracts stayed outside the repository until the test, but on the same machine used for development. They were isolated by rule, not by access control.
- Now that they have been opened, they cannot serve as a new final test.
- There is no OCR, and the output is not legal advice.

## Contributing

Forks and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem in private, see [SECURITY.md](SECURITY.md).

## License

Code under [MIT](LICENSE). The public excerpts in `evals/dev` (D10 to D12) and `evals/reservado` (H07 and H08) keep their original terms, described in each JSON file.

The IAMV Consulting name and logo are not covered by the license: replace them in your copy.

Made by [Igor Vaz](https://www.linkedin.com/in/igor-vaz/) · [IAMV Consulting](https://lp.iamv-consulting.com.br/).
