# Benchmark de 50 perguntas inéditas na SIHRD9

Em 30 de novembro de 2026, o piloto publicado do agent_datasus e o text-to-sql-chatbot acertaram as mesmas **49 de 50 perguntas (98%)**. Os 100 resultados SQL coincidiram com os respectivos gabaritos dentro da tolerância numérica. O piloto entregou quatro respostas corretas a mais em até oito segundos.

| Métrica | agent_datasus | text-to-sql-chatbot |
|---|---:|---:|
| Respostas corretas | 49/50 | 49/50 |
| Resultados SQL equivalentes nesta base | 50/50 | 50/50 |
| SQL coerente com a pergunta na revisão | 50/50 | 50/50 |
| Recusas / esclarecimentos / erros técnicos | 0 / 0 / 0 | 0 / 0 / 0 |
| p50 da resposta completa | 4,25 s | 4,37 s |
| p95 da resposta completa | 12,30 s | 17,21 s |
| Respostas corretas em até 8 s | 44/50 | 40/50 |

**A única falha foi a V38, em ambos.** A pergunta pedia a amplitude das latitudes municipais do Acre arredondada a quatro casas. O valor para exibição era **3,2660 graus**. Os dois agentes aplicaram o arredondamento em SQL ao tipo FLOAT, e a resposta exibiu **3,2660000324249268**. A diferença está dentro da tolerância numérica de 0,0000005 adotada para comparar resultados, mas a apresentação descumpriu um pedido explícito. Nenhuma pergunta teve acerto exclusivo de um agente.

## Construção do gabarito

A amostra contém cinco perguntas de cada um de dez temas. São eles calendário e fluxo temporal, permanência e acompanhante, componentes financeiros, perfil e composição, completude e consistência, diagnósticos e dicionários, rede de atendimento, cadastros e território, procedimentos e vínculos e indicadores municipais.

Antes de enviar qualquer pergunta aos agentes, duas consultas por item foram executadas na mesma base. As 50 duplas devolveram as mesmas linhas, inclusive ordem e valores, sem truncamento e sem células nulas no resultado final. O gabarito guarda o enunciado, os dois SQLs, os nomes de colunas e todas as linhas esperadas. Três itens tiveram zero como resposta. Na V45, por exemplo, 88.077 AIHs tinham procedimento com prefixo 03 e 76.952 tinham prefixo 04. Nenhuma tinha os dois na mesma internação. As contagens intermediárias dos três casos estão na [contraprova dos zeros](contraprova_zeros.json). O gabarito e o levantamento de exposição foram congelados por SHA-256 antes da execução.

A revisão de novidade comparou os enunciados e as consultas com o acervo de 696 perguntas anteriores distintas e examinou os vizinhos mais próximos. Seis candidatas próximas foram substituídas antes do congelamento. A busca literal nos 329 arquivos examinados encontrou zero enunciados completos repetidos. A amostra foi elaborada a partir do esquema e inclui operações que os agentes já conhecem. O resultado mede generalização para novas perguntas nesse banco. O teste não mede exposição no pré-treinamento nem representa uma amostra aleatória de tráfego real.

## Execução e critérios

O piloto rodou em um clone da main no commit 9a24d6e. O original rodou no checkout 186f11b com as alterações locais que compunham a versão anteriormente avaliada. Os hashes das fontes avaliadas estão no manifesto. Ambos usaram o mesmo arquivo SIHRD9 de 30.770.999.296 bytes, gpt-6-luna com esforço low, leitura no DuckDB com quatro threads e limite de 15 segundos por SQL. Cada agente recebeu somente o enunciado em uma sessão independente. Houve uma chamada por vez para cada agente, em ordens deslocadas, com os dois agentes executados em paralelo. As fontes e a integridade do gabarito foram conferidas ao final.

O tempo vai do envio HTTP até a resposta completa, incluindo todo o fluxo de eventos do chatbot original. A p95 usa interpolação inclusiva. Houve uma execução por pergunta e por agente. A diferença de 4,91 s na p95 descreve esta rodada. O benchmark de oito conversas mede outro cenário, com contexto entre turnos e tempo até a exibição no navegador.

## Arquivos

- [50 perguntas, SQL esperado, contraprova e respostas em CSV](perguntas_e_gabarito.csv)
- [Gabarito estruturado com todas as linhas](ground_truth.json)
- [Respostas, SQL gerado, tempos e julgamento por pergunta](por_pergunta.csv)
- [Métricas consolidadas](metricas.csv)
- [Revisão de proximidade com perguntas anteriores](exposicao.json)
- [Manifesto de versões e hashes](congelamento.json)
