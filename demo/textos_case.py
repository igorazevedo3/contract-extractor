"""Textos da apresentação do case. As seções são as mesmas em todos os cases da IAMV."""

PT = {
    'tipo': 'Case de AI Engineering',
    'titulo': 'O contrato traz dois preços.',
    'destaque': 'Qual vale?',
    'chamada': 'O Contract Extractor lê um contrato de serviços e devolve 11 informações e 3 alertas, cada um com a '
               'frase que o comprova. Quando o texto deixa dúvida, quem decide é você.',
    'ver': 'Resolver a dúvida',
    'ler': 'Ler um contrato meu',
    'apoio': 'Os exemplos são gravados. Não precisa de cadastro nem de chave.',
    'prova': 'O que a IA encontrou',
    'duvida': 'Dois valores para a mesma mensalidade. Ela não escolhe: mostra as frases e pergunta.',
    'fonte': 'Leitura real da IA, gravada. O contrato é fictício.',
    'problema': ('O problema',
                 'Conferir partes, prazo, preço e multa em um contrato é um trabalho repetitivo, e um detalhe passa. '
                 'Um LLM sozinho pode preencher o que o contrato não diz.'),
    'solucao': ('A solução',
                'O LLM propõe cada valor e copia a frase. Regras em código conferem se a frase existe e sustenta o '
                'valor, além de CNPJ, datas e somas. O que continua em dúvida vai para uma pessoa.'),
    'resultado': 'Acertou 99% dos campos nos contratos de ajuste e 85% nos inéditos. Os evals mostram o que melhorar.',
    'numeros': (
        ('106/124', 'campos certos, em 8 contratos guardados até o fim'),
        ('167/168', 'campos certos, nos 12 contratos usados para ajustar'),
        ('4', 'erros críticos nos inéditos, o primeiro ponto a melhorar. A meta era zero'),
        ('US$ 0,0057', 'por contrato inédito, em média'),
    ),
    'leitura': ('Como ler esse resultado',
                'Nos inéditos, ele não atingiu a meta. Isso não invalida a solução. É um alerta para continuar '
                'melhorando, com evals ao longo do tempo. O LLM sozinho acertou 114 dos 124 campos: as regras, escritas '
                'a partir dos contratos de ajuste, recusaram respostas certas. Elas também reduziram os erros críticos '
                'de 10 para 4. São só 8 contratos, lidos duas vezes cada. Por enquanto, trate cada leitura como um '
                'rascunho e confira no contrato.'),
    'metodo': 'Ver o método e as notas',
    'avaliar': 'Como avaliar',
    'valor': ('Quero entender o valor', 'Dois minutos, sem código'),
    'passos': ('Abra o contrato com dois preços e escolha qual vale.',
               'Clique em “onde está” para ver a frase no contrato.',
               'Pergunte pelos riscos e baixe o resumo.'),
    'sem_preco': 'Ver um contrato sem preço, em que a IA não supõe um',
    'abrir': 'Abrir a demo',
    'engenharia': ('Quero avaliar a engenharia', 'Código, medição e decisões'),
    'tecnico': 'Demo com o modo técnico aberto',
    'arquivos': (('extrator/validacao.py', 'Regras que conferem o LLM'),
                 ('evals/README.md', 'Evals, com 8 contratos guardados até o fim'),
                 ('docs/decisoes.md', 'Registro de decisões e do que deu errado')),
    'repositorio': 'Abrir o repositório',
    'usar': 'Como usar',
    'gratis': ('De graça, na demo',
               'Quatro contratos fictícios, com leituras gravadas. Dá para decidir, corrigir e baixar o resumo.',
               'Escolher um contrato'),
    'chave': ('Com a sua chave da OpenAI',
              'Cole um contrato público ou fictício, ou anexe um PDF. Custa cerca de US$ 0,006 por leitura, na sua '
              'conta. A chave e o contrato não são gravados.',
              'Usar a minha chave'),
    'maquina': ('Na sua máquina',
                'Clone o projeto e rode com dois comandos. O guia também diz o que mudar para extrair outros campos.',
                'Ver o passo a passo'),
    'guia': 'README.pt.md#rode-na-sua-máquina',
    'papel': 'Definição do produto, decisões e direção dos agentes que escreveram o código.',
    'site': 'Site da IAMV',
    'licenca': 'Código aberto sob licença MIT. A leitura não é parecer jurídico.',
}

EN = {
    'tipo': 'AI engineering case',
    'titulo': 'The contract has two prices.',
    'destaque': 'Which one counts?',
    'chamada': 'Contract Extractor reads a Brazilian service contract and returns 11 fields and 3 alerts, each with the '
               'sentence that supports it. When the text leaves a doubt, you decide.',
    'ver': 'Settle the doubt',
    'ler': 'Read my own contract',
    'apoio': 'The examples are recorded. No sign-up, no key. The demo is in Portuguese, like the contracts.',
    'prova': 'What the AI found',
    'duvida': 'Two amounts for the same monthly fee. It does not pick one: it shows the sentences and asks.',
    'fonte': 'A real reading by the AI, recorded. The contract is fictional.',
    'problema': ('The problem',
                 'Checking parties, dates, prices and penalties in a contract is repetitive work, and details slip '
                 'through. An LLM on its own can fill in what the contract does not say.'),
    'solucao': ('The solution',
                'The LLM proposes each value and copies the sentence. Rules in code check that the sentence exists and '
                'supports the value, and also check tax IDs, dates and sums. What is still in doubt goes to a person.'),
    'resultado': 'It got 99% of fields right on the tuning contracts and 85% on unseen ones. Evals show what to improve.',
    'numeros': (
        ('106/124', 'fields right, on 8 contracts held back until the end'),
        ('167/168', 'fields right, on the 12 contracts used for tuning'),
        ('4', 'critical errors on unseen contracts, the first thing to improve. The bar was zero'),
        ('US$0.0057', 'per unseen contract, on average'),
    ),
    'leitura': ('How to read this result',
                'On unseen contracts, it missed the bar. That does not invalidate the solution. It is a warning to keep '
                'improving, with evals over time. The LLM alone got 114 of the 124 fields right: the rules, written from '
                'the tuning contracts, rejected correct answers. They also cut critical errors from 10 to 4. There are '
                'only 8 contracts, read twice each. For now, treat each reading as a draft and check the contract.'),
    'metodo': 'See the method and the scores (in Portuguese)',
    'avaliar': 'How to review',
    'valor': ('I want to see the value', 'Two minutes, no code'),
    'passos': ('Open the contract with two prices and choose which one counts.',
               'Click “onde está” (where it is) to see the sentence in the contract.',
               'Ask about the risks and download the summary.'),
    'sem_preco': 'See a contract with no price, where the AI does not guess one',
    'abrir': 'Open the demo',
    'engenharia': ('I want to review the engineering', 'Code, measurement and decisions'),
    'tecnico': 'Demo with technical mode on',
    'arquivos': (('extrator/validacao.py', 'The rules that check the LLM'),
                 ('evals/README.md', 'Evals, with 8 contracts held back until the end'),
                 ('docs/decisoes.md', 'Log of decisions and of what went wrong')),
    'repositorio': 'Open the repository',
    'usar': 'How to use',
    'gratis': ('Free, on the demo',
               'Four fictional contracts, with recorded readings. You can decide, correct and download the summary.',
               'Choose a contract'),
    'chave': ('With your OpenAI key',
              'Paste a public or fictional contract, or attach a PDF. It costs about US$0.006 per reading, on your '
              'account. The key and the contract are not stored.',
              'Use my key'),
    'maquina': ('On your machine',
                'Clone the project and run it with two commands. The guide also says what to change to extract other '
                'fields.',
                'See the steps'),
    'guia': 'README.md#run-it-on-your-machine',
    'papel': 'Product definition, decisions and direction of the agents that wrote the code.',
    'site': 'IAMV website',
    'licenca': 'Open source under the MIT license. The output is not legal advice.',
}

TEXTOS = {'pt': PT, 'en': EN}
