# Quatro agentes nas 32 perguntas fora da amostra de ajustes

A liderança em respostas corretas nesta amostra ficou com health-system-chatbot e text-to-sql-chatbot (23/32). O agent_datasus acertou 20 das 32. As diferenças pareadas entre esse agente e cada líder estão na tabela abaixo.

| Agente | Acurácia nas 100 anteriores | Corretas nas 32 | Acurácia nas 32 | Parciais | Incorretas | Sem resposta | Erros |
|---|---:|---:|---:|---:|---:|---:|---:|
| health-system-chatbot | 69% | 23/32 | 71,88% | 7 | 2 | 0 | 0 |
| text-to-sql-chatbot | 66% | 23/32 | 71,88% | 9 | 0 | 0 | 0 |
| agent_datasus | 100% | 20/32 | 62,50% | 0 | 2 | 10 | 0 |
| agent-txt2sql-langgraph | 63% | 18/32 | 56,25% | 7 | 4 | 0 | 3 |

## Qualidade da consulta e da resposta

| Agente | SQL executado | Resultado equivalente | SQL semântico | Resposta completa | Resposta, SQL e resultado corretos | Fidelidade | Alucinação |
|---|---:|---:|---:|---:|---:|---:|---:|
| health-system-chatbot | 32/32 | 29/32 | 26/32 | 24/32 | 21/32 | 32/32 | 0/32 |
| text-to-sql-chatbot | 32/32 | 29/32 | 28/32 | 23/32 | 22/32 | 31/32 | 1/32 |
| agent_datasus | 22/32 | 20/32 | 19/32 | 20/32 | 19/32 | 22/22 | 0/22 |
| agent-txt2sql-langgraph | 29/32 | 19/32 | 17/32 | 21/32 | 15/32 | 25/29 | 4/29 |

A fidelidade compara o texto aos dados obtidos pelo próprio agente. Fidelidade e alucinação usam as tentativas com julgamento conclusivo como denominador. A métrica conjunta exige resposta final correta, SQL semanticamente correto e equivalência do resultado na mesma pergunta.

## Desempenho e eficiência

| Agente | Média (s) | Mediana (s) | p95 (s) | Chamadas por pergunta | Tokens nas 32 | Custo estimado nas 32 (US$) |
|---|---:|---:|---:|---:|---:|---:|
| health-system-chatbot | 6,01 | 5,75 | 9,29 | 2,00 | 435.833 | 0,01522 |
| text-to-sql-chatbot | 5,60 | 4,79 | 9,64 | 2,00 | 436.072 | 0,01502 |
| agent_datasus | 3,66 | 3,40 | 5,72 | 1,22 | 234.435 | 0,00870 |
| agent-txt2sql-langgraph | 7,75 | 7,10 | 12,78 | 2,81 | 568.037 | 0,01853 |

O custo usa a tarifação congelada do benchmark e inclui apenas a inferência dos agentes. As latências do agent_datasus vêm da execução anterior, com quatro perguntas em paralelo. Na nova rodada, até quatro processos dividiram o computador entre as três implementações.

## Comparação pareada com agent_datasus

| Outro agente | Ambos acertaram | Só agent_datasus | Só o outro | Nenhum acertou | p de McNemar |
|---|---:|---:|---:|---:|---:|
| agent-txt2sql-langgraph | 12 | 8 | 6 | 6 | 0,791 |
| health-system-chatbot | 16 | 4 | 7 | 5 | 0,549 |
| text-to-sql-chatbot | 17 | 3 | 6 | 6 | 0,508 |

Entre as 10 perguntas em que agent_datasus se absteve ou pediu esclarecimento, health-system-chatbot acertou 5, text-to-sql-chatbot acertou 4, agent-txt2sql-langgraph acertou 4.

O teste exato de McNemar é bicaudal e usa somente as perguntas nas quais os dois agentes divergiram. As comparações são exploratórias.

## Procedência

Foram mantidas as 32 perguntas elegíveis que ficaram fora das 100, o gabarito e o arquivo DuckDB SIHRD9. As 32 tentativas e os 32 pareceres de agent_datasus são cópias verificadas da auditoria anterior. Os outros três agentes geraram 96 respostas novas, uma sessão independente por pergunta. Os arquivos de código e as dependências registrados para esses agentes coincidem com os da comparação das 100. O modelo foi gpt-6-luna para a geração e para o juiz. Os agentes receberam a pergunta e seus contextos usuais. As notas consideram o texto efetivamente entregue, com reexecução de SQL, conferência de fidelidade e reconciliação conforme o protocolo anterior.

As perguntas pertencem à coleção já revisada. A comparação mede transferência para o complemento das 100 neste banco. A distribuição de tipos de pergunta e a variabilidade do modelo limitam a extrapolação para produção. Os catálogos SIHRD9 carregados pelos motores SUS de health-system-chatbot e text-to-sql-chatbot incluem cinco exemplos resolvidos cada. Nenhum dos 32 enunciados aparece literalmente nesses catálogos após normalização de caixa, acentos e pontuação. Essa verificação não exclui exemplos com a mesma intenção escritos de outra forma.

[Métricas completas](metricas.csv) · [Comparação por pergunta](comparacao_32.csv) · [128 respostas individuais](resultados_individuais.csv) · [Comparações pareadas](pares.csv) · [Desempenho por categoria e dificuldade](estratos.csv) · [Versões avaliadas](versions.json) · [Amostra e referência](amostra.json).
