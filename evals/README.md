# Revisão do gabarito · Onda 01

**Gabaritos congelados antes da primeira execução.** O [manifesto](manifesto.json) registra os hashes do material aprovado. Em [dev](dev/), cada documento corresponde ao JSON de mesmo ID. Os valores monetários estão em centavos. `null` significa ausência, exceto se a chave aparecer em `conflitos`.

| Entrada | Gabarito | Ponto de atenção |
|---|---|---|
| [D01](dev/D01.txt) | [JSON](dev/D01.json) | Parcela de R$ 3.200 e total de R$ 38.400 |
| [D02](dev/D02.txt) | [JSON](dev/D02.json) | Parcela de R$ 875,50; não calcular o total |
| [D03](dev/D03.txt) | [JSON](dev/D03.json) | R$ 1.480 e R$ 1.840 em conflito; exigir revisão |
| [D04](dev/D04.txt) · [D05](dev/D05.txt) · [D06](dev/D06.txt) | [D04](dev/D04.json) · [D05](dev/D05.json) · [D06](dev/D06.json) | Conferir partes, vigência e riscos |
| [D07](dev/D07.txt) · [D08](dev/D08.txt) · [D09](dev/D09.pdf) | [D07](dev/D07.json) · [D08](dev/D08.json) · [D09](dev/D09.json) | O TXT de D09 é transcrição de controle, não um segundo caso |
| [D10](dev/D10.txt) · [D11](dev/D11.txt) · [D12](dev/D12.txt) | [D10](dev/D10.json) · [D11](dev/D11.json) · [D12](dev/D12.json) | Excertos da AGU: prorrogação condicional, multa e extinção com aviso |

**Recorte aprovado:** D10–D12 entram na campanha de desenvolvimento e terão resultados discriminados no relatório. Testam cláusulas e abstenção, sem medir a extração em contratos B2B completos. A origem, atribuição, condições de citação e licença CC BY-ND estão no JSON de cada excerto. Não presumir autorização de adaptação.

Os dois [exemplos few-shot](exemplos/) são externos às medições. O conjunto reservado permanece com Igor até a avaliação final; apenas o hash de seu manifesto fica no repositório.

Para conferir a integridade local: `uv sync --frozen` e depois `./scripts/verify.sh`. Esses testes validam o material de desenvolvimento sem chamar o modelo. A interpretação das cláusulas depende da revisão de Igor.
