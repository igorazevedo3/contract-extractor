# Extrator de contratos B2B em PT-BR

[Read in English](README.md) · **[Ver o case](https://contract-extractor-v1.streamlit.app/?lang=pt)** · [Abrir a demo](https://contract-extractor-v1.streamlit.app/demo)

**Lê um contrato de serviços e devolve 11 campos e 3 alertas, cada um com a frase que o comprova. Quando o texto deixa dúvida, quem decide é uma pessoa.** É um experimento de engenharia de IA: compara três formas de escrever o prompt e mede quanto regras em código corrigem o modelo.

**Resultado: reprovado no teste final.** O extrator acertou 99% dos campos nos contratos usados para ajustá-lo e 85% em contratos inéditos. Pelos critérios definidos antes das campanhas, não está pronto para uso real.

| Você quer | Comece por aqui |
|---|---|
| Entender o valor, sem código | [Página do case](https://contract-extractor-v1.streamlit.app/?lang=pt) e depois o [contrato com dois preços](https://contract-extractor-v1.streamlit.app/demo?exemplo=D03) |
| Avaliar a engenharia | [Modo técnico](https://contract-extractor-v1.streamlit.app/demo?exemplo=D03&tecnico=1), [regras que conferem o LLM](extrator/validacao.py), [evals](evals/README.md) e [decisões](docs/decisoes.md) |
| Ler um contrato seu | [Demo com a sua chave da OpenAI](https://contract-extractor-v1.streamlit.app/demo?chave=1). [O que acontece com a chave](#a-sua-chave-da-openai) |
| Clonar e adaptar | [Rodar na sua máquina](#rode-na-sua-máquina), [extrair outros campos](#extrair-outros-campos) e [trocar a marca](#trocar-a-marca) |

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

## A sua chave da OpenAI

Os exemplos da demo são gravados: não pedem chave nem têm custo. Para ler um contrato seu, a demo usa a sua chave. Uma leitura custa cerca de US$ 0,006, na sua conta, e contratos longos custam mais.

- **Ela não é gravada.** A chave e o contrato ficam na memória da sua sessão, no servidor da demo, e somem ao recarregar a página. A chave não aparece na tela, no log nem no JSON. Há [testes](demo/test_demo.py) para isso.
- **Ela nunca é trocada.** Uma leitura com a sua chave só usa a sua chave. Se ela falhar, nenhuma outra entra no lugar.
- **Crie uma chave só para isso,** com [validade curta e limite de gasto](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety), e revogue no fim. Se preferir não enviar uma chave ao servidor de outra pessoa, rode o projeto na sua máquina.

Use só contratos públicos ou fictícios: o texto vai para a OpenAI.

## Rode na sua máquina

Precisa do [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/igorazevedo3/contract-extractor.git
cd contract-extractor
uv sync --project demo --frozen
uv run --project demo --frozen streamlit run demo/app.py
```

A página do case abre em http://localhost:8501, e a demo, em http://localhost:8501/demo. Para usar uma chave guardada em `.env`, sem digitar na tela, veja o [modo local](docs/04-tela.md#dois-modos).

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

## Extrair outros campos

Outro tipo de contrato pede mudança no código, e não só um arquivo novo:

| O quê | Onde |
|---|---|
| Campos e alertas | `extrator/schema.py` |
| Instruções e exemplos para o LLM | `extrator/pipeline.py`, `extrator/prompts.py` e `evals/exemplos/` |
| Regras que conferem cada campo | `extrator/validacao.py` e `extrator/precos.py`. É a maior mudança |
| Nomes, perguntas e exemplos da demo | `demo/conversa.py` e `demo/revisao.py` |
| Contratos com resposta conhecida | `evals/dev/`. Sem eles, não dá para saber se funciona |

O extrator está travado por hash, para que as notas publicadas possam ser recalculadas. Ao mudar qualquer arquivo de `extrator/`, os testes que recalculam as campanhas falham. Na sua cópia, isso é esperado: rode a sua própria avaliação e troque os resultados.

## Trocar a marca

| O quê | Onde |
|---|---|
| Nome, assinatura e links | `demo/marca.py` |
| Cores e fontes | `demo/.streamlit/config.toml`, topo de `demo/case.css` e o estilo em `demo/leitor.py` |
| Logo | `demo/logo-iamv.png` |
| Textos da página do case | `demo/textos_case.py` |

## Limitações

- A amostra é pequena, e as duas leituras do mesmo contrato não são independentes. Onde só três ou quatro contratos trazem um campo, um erro já fica abaixo do limite de 80%.
- Seis dos oito contratos inéditos são sintéticos. Os outros dois são trechos de minutas públicas com campos em branco.
- Os contratos inéditos ficaram fora do repositório até o teste, mas na mesma máquina do desenvolvimento. O isolamento foi por regra, não por bloqueio de acesso.
- Agora que foram abertos, não servem para um novo teste final.
- Não há OCR, e a saída não é parecer jurídico.

## Contribuir

Forks e pull requests são bem-vindos: veja o [CONTRIBUTING.md](CONTRIBUTING.md#como-contribuir). Para avisar de um problema de segurança em particular, veja o [SECURITY.md](SECURITY.md#segurança).

## Licença

Código sob [MIT](LICENSE). Os trechos públicos em `evals/dev` (D10 a D12) e `evals/reservado` (H07 e H08) mantêm as condições de origem, descritas no JSON de cada um.

O nome e o logo da IAMV Consulting não entram na licença: troque na sua cópia.

Feito por [Igor Vaz](https://www.linkedin.com/in/igor-vaz/) · [IAMV Consulting](https://lp.iamv-consulting.com.br/).
