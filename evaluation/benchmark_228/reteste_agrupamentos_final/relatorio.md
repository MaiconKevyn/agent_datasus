# Reteste de agrupamentos e permanência máxima

## Coortes acompanhadas

| Grupo | Corretas na rodada atual | IDs que perderam o acerto |
|---|---:|---|
| 18 originais | 18/18 | Nenhum |
| 15 recuperadas | 14/15 | GT143 (Unanswered) |

## Verificação dos três casos

**GT072** — Qual o total de internações de residentes no Maranhão e no Rio Grande do Sul, considerando o estado de residência do paciente?

Classificação anterior: Partially Correct. Atual: Correct. Valores, rótulos e texto conferidos com a referência.

> UF de residência: MA — Internações (AIHs): 7.794.187.
> UF de residência: RS — Internações (AIHs): 13.478.037.
> Total das UFs selecionadas: 21.272.224 internações.

**GT101** — Qual foi o maior número de dias de permanência registrado em uma internação?

Classificação anterior: Unanswered. Atual: Correct. Valores, rótulos e texto conferidos com a referência.

> Maior permanência registrada por internação (dias): 364.

**GT179** — Qual a taxa de mortalidade por raça/cor identificada?

Classificação anterior: Partially Correct. Atual: Correct. Valores, rótulos e texto conferidos com a referência.

> Raça/cor (dicionário): Amarela — Óbitos por 100 AIHs com desfecho informado (%): 4,30.
> Raça/cor (dicionário): Branca — Óbitos por 100 AIHs com desfecho informado (%): 4,94.
> Raça/cor (dicionário): Indígena — Óbitos por 100 AIHs com desfecho informado (%): 2,06.
> Raça/cor (dicionário): Parda — Óbitos por 100 AIHs com desfecho informado (%): 3,70.
> Raça/cor (dicionário): Preta — Óbitos por 100 AIHs com desfecho informado (%): 5,20.

## Resultado das 100 perguntas

| Resultado | Original | Após cadastros | Atual |
|---|---:|---:|---:|
| Corretas | 18 | 31 | 33 |
| Parciais | 11 | 11 | 7 |
| Incorretas | 1 | 2 | 3 |
| Sem resposta | 69 | 55 | 54 |
| Erros de execução | 1 | 1 | 3 |

## Casos das duas coortes sem acerto integral

**GT143** — Quantas internações por acidente vascular cerebral inespecífico foram registradas?

Classe anterior: Correct. Atual: Unanswered. O texto entregue mudou em relação à rodada em que a pergunta recebeu acerto.

O esquema não permite identificar especificamente internações por acidente vascular cerebral inespecífico: não foi fornecido um código CID para esse diagnóstico, e não devo atribuir um código por memória.


## Rodada intermediária

Na [primeira tentativa de correção](../reteste_agrupamentos/relatorio.md), o máximo e as taxas por categoria já foram recuperados. O planejador ainda podia devolver somente a soma das UFs. A versão final também trata a contagem simples de AIHs no plano, gerando o detalhamento e o total quando há múltiplas UFs selecionadas. O teste final repetiu as 100 perguntas desde o início.


## Método

As coortes foram determinadas pelas classificações das duas rodadas anteriores. Cada pergunta teve uma nova execução em processo e conversa independentes. O benchmark manteve gpt-6-luna, esforço baixo, quatro sessões paralelas, referência e rubrica congeladas. A classificação inclui a revisão de fidelidade e a reconciliação do protocolo original. A conferência adicional dos três casos compara a tabela e a resposta exibida, insensível à ordem das linhas e com arredondamento de taxas a duas casas decimais.

SHA-256 da amostra: `851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0`. SHA-256 do banco: `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. Os arquivos coincidem nas três rodadas. A amostra orientou o desenvolvimento e cada pergunta foi avaliada uma vez nesta rodada.

[Comparação das 100 perguntas](comparacao_100.csv) · [Execuções](attempts/agent_datasus/) · [Avaliações](scores/agent_datasus/) · [Versão avaliada em relação ao commit de base](implementacao.patch)
