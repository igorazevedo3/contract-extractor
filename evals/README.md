# Revisão do gabarito · Onda 01

**Em revisão, antes do congelamento.** Em [dev](dev/), compare cada documento ao JSON de mesmo ID. Os valores monetários estão em centavos. `null` significa ausência, exceto se a chave aparecer em `conflitos`. Confira os trechos aceitos, as negações e os alertas. Informe divergências pelo ID e campo.

| Entrada | Gabarito | Ponto de atenção |
|---|---|---|
| [D01](dev/D01.txt) | [JSON](dev/D01.json) | Parcela de R$ 3.200 e total de R$ 38.400 |
| [D02](dev/D02.txt) | [JSON](dev/D02.json) | Parcela de R$ 875,50; não calcular o total |
| [D03](dev/D03.txt) | [JSON](dev/D03.json) | R$ 1.480 e R$ 1.840 em conflito; exigir revisão |
| [D04](dev/D04.txt) · [D05](dev/D05.txt) · [D06](dev/D06.txt) | [D04](dev/D04.json) · [D05](dev/D05.json) · [D06](dev/D06.json) | Conferir partes, vigência e riscos |
| [D07](dev/D07.txt) · [D08](dev/D08.txt) · [D09](dev/D09.pdf) | [D07](dev/D07.json) · [D08](dev/D08.json) · [D09](dev/D09.json) | O TXT de D09 é transcrição de controle, não um segundo caso |
| [D10](dev/D10.txt) · [D11](dev/D11.txt) · [D12](dev/D12.txt) | [D10](dev/D10.json) · [D11](dev/D11.json) · [D12](dev/D12.json) | Excertos da AGU: prorrogação condicional, multa e extinção com aviso |

**Decisão antes de congelar:** os três excertos são de contratação pública, sem identificação de empresas ou preços preenchidos. São úteis para testar cláusulas e abstenção, mas não medem a extração em contratos B2B completos. A origem, atribuição, condições de citação e licença CC BY-ND estão no JSON de cada excerto. Não presumir autorização de adaptação. Confirmar o recorte com Igor antes de incluir na campanha.

Os dois [exemplos few-shot](exemplos/) são externos às medições. Revisar H separadamente, seguindo o guia do pacote privado. Não enviar documentos ou correções de H para a PR. Após a revisão, registrar o manifesto definitivo e o compromisso de integridade de H.

Para conferir a integridade local: `uv sync --frozen` e depois `./scripts/verify.sh`. Esses testes validam o material de desenvolvimento sem chamar o modelo. A interpretação das cláusulas depende da revisão de Igor.
