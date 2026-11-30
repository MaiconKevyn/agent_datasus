# Benchmark atualizado dos quatro agentes no SIHRD9

Em 100 perguntas por agente, o agent_datasus obteve 100 respostas corretas, seguido por health-system-chatbot (69), text-to-sql-chatbot (66) e agent-txt2sql-langgraph (63). Os quatro acertaram juntos 44 perguntas. Em 19, apenas o agent_datasus acertou.

![Acurácia, latência, tokens e custo](comparativo.png)

## Qualidade e confiabilidade

| Métrica | agent_datasus | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph |
|---|---:|---:|---:|---:|
| Resposta correta | 100% | 69% | 66% | 63% |
| Parcial | 0% | 27% | 32% | 17% |
| Incorreta | 0% | 1% | 2% | 6% |
| Sem resposta | 0% | 0% | 0% | 0% |
| Erro de execução | 0% | 3% | 0% | 14% |
| Texto completo | 100% | 72% | 68% | 67% |
| Execução SQL bem-sucedida | 100% | 97% | 100% | 86% |
| Semântica SQL correta | 95% | 85% | 88% | 59% |
| Resultado SQL equivalente | 97% | 92% | 89% | 68% |
| Resultado SQL equivalente pelo comparador estrito | 79% | 80% | 76% | 56% |
| Texto correto, SQL semântico e resultado equivalente | 93/100 | 62/100 | 62/100 | 56/100 |
| Fidelidade aos próprios resultados | 98,0% (97/99) | 95,9% (93/97) | 92,0% (92/100) | 88,4% (76/86) |
| Alucinação apontada pela revisão | 2,0% (2/99) | 4,1% (4/97) | 8,0% (8/100) | 11,6% (10/86) |

As cinco classes de resposta são mutuamente exclusivas. A acurácia geral inclui erros e recusas no denominador. Fidelidade e alucinação usam as respostas com parecer conclusivo para o respectivo critério. No agent_datasus, a revisão de fidelidade marcou GT077 e GT114 e deixou a GT078 inconclusiva. O juiz de correção textual aceitou as três.

## Desempenho e uso dos modelos

| Métrica | agent_datasus | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph |
|---|---:|---:|---:|---:|
| Latência média (s) | 4,63 | 8,49 | 8,04 | 9,55 |
| Mediana (s) | 2,82 | 5,76 | 5,22 | 6,56 |
| p90 (s) | 5,08 | 10,27 | 10,18 | 12,33 |
| p95 (s) | 14,70 | 13,03 | 11,53 | 13,98 |
| Máxima (s) | 45,62 | 100,07 | 120,72 | 113,52 |
| Tempo SQL médio instrumentado (s) | 2,33 | 0,70 | 2,71 | 2,88 |
| Chamadas ao LLM por pergunta | 1,01 | 2,04 | 2,00 | 2,70 |
| Tokens de entrada por pergunta | 5.802 | 14.104 | 13.223 | 16.661 |
| Tokens de saída por pergunta | 154 | 512 | 471 | 656 |
| Tokens totais | 595.558 | Indisponível | 1.369.463 | 1.731.657 |
| Custo médio estimado por pergunta (US$) | 0,000135 | 0,000483 | 0,000463 | 0,000576 |
| Custo estimado das 100 (US$) | 0,013520 | Indisponível | 0,046300 | 0,057571 |

A instrumentação de uso ficou incompleta na GT197 do health-system-chatbot. Foram observados pelo menos 1.447.006 tokens e US$ 0,047861955. As médias de tokens e custo desse agente usam as 99 tentativas com telemetria completa. As estimativas aplicam as tarifas congeladas do benchmark e cobrem somente a inferência dos agentes. O tempo SQL usa os registros instrumentados e pode incluir validação ou preparo.

## Acertos por dificuldade

| Métrica | agent_datasus | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph |
|---|---:|---:|---:|---:|
| Fáceis | 36/36 | 35/36 | 36/36 | 29/36 |
| Médias | 38/38 | 24/38 | 19/38 | 19/38 |
| Difíceis | 26/26 | 10/26 | 11/26 | 15/26 |

Em 24 perguntas para cada um dos agentes health-system-chatbot e text-to-sql-chatbot, o resultado SQL foi equivalente e a resposta final perdeu parte ou todo o crédito. O agent-txt2sql-langgraph teve 14 erros de execução. Nas perguntas difíceis, acertou 15 de 26, acima dos dois chatbots.

## Como o comparativo foi atualizado

Foram consolidadas 400 tentativas reais, com uma sessão por agente e pergunta, o modelo gpt-6-luna e o mesmo banco e amostra (seed 42). Para agent_datasus foi usada a rodada final após as correções. Para os demais, os arquivos de execução arquivados coincidiram com os checkouts locais. Foram aproveitadas as 300 respostas já registradas. Somente a referência da GT051 mudou. Seu SQL foi reexecutado e as três respostas foram reavaliadas com a mesma rubrica. health-system-chatbot e text-to-sql-chatbot passaram de parciais a corretas, enquanto agent-txt2sql-langgraph permaneceu parcial.

O agent_datasus foi aperfeiçoado em rodadas sucessivas sobre estas perguntas. O placar mede o desempenho nesta amostra de desenvolvimento. As latências também vêm de rodadas distintas. Na rodada original, os quatro agentes executaram em paralelo por pergunta. No reteste, quatro perguntas do agent_datasus puderam executar simultaneamente.

[Métricas completas](metricas.csv) · [400 respostas, SQLs e pareceres](resultados_individuais.csv) · [Categorias e dificuldade](estratos.csv) · [Comparações pareadas](pares.csv) · [Sobreposição por ID](sobreposicao.json) · [Metodologia e fórmulas](../README.md) · [Amostra corrigida](amostra.json) · [Procedência](procedencia.json) · [Script de consolidação](consolidar.py).
