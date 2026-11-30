# Benchmark de agentes Text-to-SQL no SIH-RD

**health-system-chatbot teve a maior acurácia textual observada, com 68,0% de respostas corretas.** A avaliação inclui 400 tentativas dos quatro agentes e as mesmas 100 perguntas em todos os denominadores. A recomendação prioriza resposta integralmente correta. SQL, latência e custo ajudam a decidir entre sistemas próximos.

![Comparativo de acurácia, latência, tokens e custo](comparativo.png)

## Ranking e desempenho

| Posição | Implementação | Resposta correta | SQL equivalente | p50 (s) | p95 (s) | Chamadas/pergunta | Custo/100 (US$) |
|---|---|---|---|---|---|---|---|
| 1 | health-system-chatbot | 68,0% | 91,0% | 5,76 | 13,03 | 2,04 | n/d |
| 2 | text-to-sql-chatbot | 65,0% | 88,0% | 5,22 | 11,53 | 2,00 | 0,0463 |
| 3 | agent-txt2sql-langgraph | 63,0% | 68,0% | 6,56 | 13,98 | 2,70 | 0,0576 |
| 4 | agent_datasus | 18,0% | 23,0% | 2,35 | 3,84 | 1,02 | 0,0108 |

Ordenação por acurácia textual, com equivalência de resultado SQL e depois latência mediana para desempate. A classificação descreve esta rodada. Cada pergunta teve uma sessão por implementação, o que permite medir cobertura, erros e recusas, mas deixa a variabilidade entre repetições da mesma pergunta em aberto.

## Gabarito e condições

Das 228 perguntas auditadas, 132 eram elegíveis para o sorteio após revisão e exclusões de amostragem. A alocação proporcional por dificuldade e categoria usou seed 42. Foram excluídas referências sem confirmação. Os SQLs utilizados foram executados sobre o mesmo arquivo físico de 211.824.495 AIHs. O manifesto contém o SHA-256 do DuckDB, as versões dos pacotes e o código local empregado.

Os modelos de geração, reparo quando acionado, síntese e julgamento foram gpt-6-luna. Cada worker recebeu somente a pergunta e um identificador opaco. A latência inclui o tempo de resposta do provedor e as consultas sob concorrência de quatro agentes. A inferência usou esforço baixo. Houve uma falha de inicialização do adaptador SQLAlchemy/DuckDB antes de entrar no agente na primeira pergunta. A configuração de abertura foi corrigida e a sessão desse agente foi iniciada. O log preserva o diagnóstico. Os smoke tests e esta falha de preparação ficam fora das 400 tentativas analíticas.

## Arquiteturas testadas

| Implementação | Versão local | Caminho de resposta |
|---|---|---|
| health-system-chatbot | main · 898b472956 | Ponto de entrada run_chat do produto com motor SUS. Vinculação de valores, geração estruturada, validação SQL do host, execução controlada, reparos e redação. Pode usar resumo de execução quando a síntese falha. |
| text-to-sql-chatbot | main · 186f11b5ee | TextToSQLAgent.ask, rota de pergunta independente. Catálogo SIHRD9, vinculação de valores, SQL estruturado, EXPLAIN, execução e reparo, seguido de síntese. A conexão oferece o alias temporário internacoes. |
| agent-txt2sql-langgraph | simple_agent · feaa5a3aa5 | SimpleAgentOrchestrator da branch simple_agent. SimpleSQLAgent faz interpretação, SQL estruturado, EXPLAIN, execução, eventual reparo e redação. O contexto usa inventário de schema do repositório e consultas a dimensões. O caminho de produção examinado dispensa o grafo legado. |
| agent_datasus | main · 8956c9d3b9 | Planner com Responses API e plano tipado. Compilador determinístico limitado ao catálogo de medidas e dimensões, até duas tentativas de planejamento e renderização local. |

O código efetivo inclui alterações locais que não aparecem no hash do commit. Os arquivos runtime.tar.gz e os hashes de fonte registram esse estado. Os modos de tema, painel, conversa longa e o motor legacy do health-system-chatbot estão fora do percurso de pergunta independente avaliado.

## Confiabilidade e eficiência

| Métrica | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph | agent_datasus |
|---|---|---|---|---|
| Execução SQL | 97,0% | 100,0% | 86,0% | 30,0% |
| Equivalência tabular estrita | 79,0% | 75,0% | 56,0% | 20,0% |
| Equivalência do resultado SQL | 91,0% | 88,0% | 68,0% | 23,0% |
| Semântica SQL | 85,0% | 87,0% | 59,0% | 22,0% |
| Acurácia textual | 68,0% | 65,0% | 63,0% | 18,0% |
| Completude | 72,0% | 67,0% | 67,0% | 18,0% |
| Fidelidade entre avaliáveis | 95,9% | 92,0% | 88,4% | 89,7% |
| Alucinação entre avaliáveis | 4,1% | 8,0% | 11,6% | 3,4% |
| Respostas avaliáveis para fidelidade | 97 | 100 | 86 | 29 |
| Respostas avaliáveis para alucinação | 97 | 100 | 86 | 29 |
| Parciais | 28,0% | 33,0% | 17,0% | 11,0% |
| Sem resposta | 0,0% | 0,0% | 0,0% | 69,0% |
| Erros de execução | 3,0% | 0,0% | 14,0% | 1,0% |
| Incorretas | 1,0% | 2,0% | 6,0% | 1,0% |
| Latência média (s) | 8,49 | 8,04 | 9,55 | 2,69 |
| p50 (s) | 5,76 | 5,22 | 6,56 | 2,35 |
| p90 (s) | 10,27 | 10,18 | 12,33 | 3,42 |
| p95 (s) | 13,03 | 11,53 | 13,98 | 3,84 |
| Máxima (s) | 100,07 | 120,72 | 113,52 | 22,73 |
| Tempo médio incluindo inicialização (s) | 9,20 | 8,70 | 10,57 | 3,83 |
| Tempo SQL médio observado (s) | 0,70 | 2,71 | 2,88 | 0,38 |
| Tentativas com tempo SQL | 97 | 100 | 100 | 30 |
| Chamadas médias | 2,04 | 2,00 | 2,70 | 1,02 |
| Tokens médios de entrada | 14104,32 | 13223,14 | 16660,67 | 2411,99 |
| Tokens médios de saída | 511,90 | 471,49 | 655,90 | 158,36 |
| Tokens totais | n/d | 1369463 | 1731657 | 257035 |
| Tokens com telemetria observada | 1447006 | 1369463 | 1731657 | 257035 |
| US$ estimados das chamadas observadas | 0,0479 | 0,0463 | 0,0576 | 0,0108 |
| Tentativas com tokens completos | 99 | 100 | 100 | 100 |
| US$ por pergunta | 0,000483 | 0,000463 | 0,000576 | 0,000108 |
| US$ totais | n/d | 0,0463 | 0,0576 | 0,0108 |
| Correlação chamadas × latência | 0,71 | n/d | 0,23 | 0,75 |
| Correlação chamadas × acerto | -0,06 | n/d | 0,18 | -0,07 |

A acurácia geral usa as 100 tentativas por agente. As métricas condicionais de fidelidade e alucinação usam a contagem avaliável mostrada na tabela. Uma resposta pode ser fiel ao resultado de uma consulta que filtrou os dados errados. A correlação é descritiva, pois perguntas difíceis podem exigir mais reparos e tempo. Fórmulas, condições e preços constam na [metodologia](../README.md).

## Comparações pareadas

| A | B | Ambos acertaram | Só A | Só B | Nenhum | Δ A−B (p.p.) | p exato |
|---|---|---|---|---|---|---|---|
| agent_datasus | agent-txt2sql-langgraph | 13 | 5 | 50 | 32 | -45 | 0,0000 |
| agent_datasus | health-system-chatbot | 18 | 0 | 50 | 32 | -50 | 0,0000 |
| agent_datasus | text-to-sql-chatbot | 16 | 2 | 49 | 33 | -47 | 0,0000 |
| agent-txt2sql-langgraph | health-system-chatbot | 51 | 12 | 17 | 20 | -5 | 0,4583 |
| agent-txt2sql-langgraph | text-to-sql-chatbot | 51 | 12 | 14 | 23 | -2 | 0,8450 |
| health-system-chatbot | text-to-sql-chatbot | 58 | 10 | 7 | 25 | 3 | 0,6291 |

McNemar exato bicaudal sobre os pares discordantes. Os valores p são exploratórios e não receberam correção para as seis comparações.

## Categorias e dificuldades

| Dificuldade | N | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph | agent_datasus |
|---|---|---|---|---|---|
| easy | 36 | 97,2% | 100,0% | 80,6% | 27,8% |
| hard | 26 | 38,5% | 42,3% | 57,7% | 3,8% |
| medium | 38 | 60,5% | 47,4% | 50,0% | 18,4% |

| Categoria | N | health-system-chatbot | text-to-sql-chatbot | agent-txt2sql-langgraph | agent_datasus |
|---|---|---|---|---|---|
| agregacao_complexa | 15 | 33,3% | 46,7% | 60,0% | 0,0% |
| agregacao_simples | 12 | 83,3% | 83,3% | 66,7% | 25,0% |
| armadilha | 1 | 100,0% | 0,0% | 0,0% | 0,0% |
| filtro | 26 | 88,5% | 96,2% | 65,4% | 23,1% |
| hospital | 6 | 50,0% | 66,7% | 83,3% | 0,0% |
| join_dimensao | 20 | 60,0% | 35,0% | 60,0% | 30,0% |
| outros | 4 | 75,0% | 50,0% | 50,0% | 0,0% |
| socioeconomico | 4 | 75,0% | 50,0% | 75,0% | 25,0% |
| taxa | 5 | 80,0% | 80,0% | 60,0% | 20,0% |
| temporal | 7 | 57,1% | 57,1% | 57,1% | 14,3% |

As células mostram acurácia textual. Estratos pequenos têm grande incerteza. A planilha CSV estratos.csv também contém acurácia SQL e latência.

## Perguntas concordantes e exclusivas

**todos** (11). GT166, GT058, GT049, GT022, GT075, GT177, GT035, GT164, GT101, GT144, GT036

**nenhum** (20). GT087, GT115, GT189, GT174, GT205, GT043, GT230, GT211, GT118, GT067, GT051, GT183, GT129, GT077, GT114, GT078, GT106, GT210, GT063, GT185

**apenas health-system-chatbot** (3). GT209, GT168, GT019

**apenas text-to-sql-chatbot** (0). Nenhuma pergunta.

**apenas agent-txt2sql-langgraph** (5). GT188, GT180, GT225, GT066, GT089

**apenas agent_datasus** (0). Nenhuma pergunta.

“Nenhum” significa que nenhuma implementação entregou resposta totalmente correta, incluindo os desfechos parciais. Todas as interseções outras que as acima estão em sobreposicao.json.

## Falhas observadas

### health-system-chatbot

Ocorrências por causa principal atribuída pelo juiz ou pelo estado de execução — redacao (21), execucao (3), escopo (2), filtro (2), truncamento (2), outro (1), agregacao (1).

- **GT216 · Partially Correct** — Qual é, de 2008 a 2023, a média móvel simples de até três anos da proporção anual de internações encerradas por óbito entre as internações de residentes no Rio Grande do Sul, agrupadas pelo ano da alta? A resposta informa corretamente 4,28% em 2008, o pico de 6,71% em 2022 e 6,35% em 2023, além de descrever corretamente a janela de até três anos e o recorte por residência. Porém, omite os valores dos demais anos solicitados. O SQL calcula a média móvel das proporções anuais; seus resultados em fração correspondem aos valores em percentual quando multiplicados por 100.
- **GT227 · Execution Error** — Quais são os três procedimentos com maior número de internações para cada combinação de sexo e faixa etária (menor de 18 anos, 18 a 64 anos e 65 anos ou mais)? Conte cada AIH uma única vez por procedimento. Nao foi possivel responder com seguranca. Out of Memory Error: failed to offload data block of size 256.0 KiB (5.5 GiB/5.5 GiB used).
This limit was set by the 'max_temp_directory_size' setting.
By default, this setting utilizes the available disk space on the drive where the 'temp_directory' is located.
You can adjust this setting, by using (for example) PRAGMA max_temp_directory_size='10GiB'

Possible solutions:
* Reducing the number of threads (SET threads=X)
* Disabling insertion-order preservation (SET preserve_insertio
- **GT043 · Incorrect** — Quantas internações tiveram diagnóstico principal e pelo menos um diagnóstico secundário registrado? A resposta informa 38.440.576, valor obtido pela consulta executada, mas a referência retorna 38.552.374. A consulta executada restringe quais campos secundários considera conforme o ano de saída, enquanto a referência verifica os campos secundários sem essa restrição temporal; portanto, não calcula o mesmo escopo. A resposta fornece o número solicitado, mas ele não responde corretamente à contagem de referência.

### text-to-sql-chatbot

Ocorrências por causa principal atribuída pelo juiz ou pelo estado de execução — redacao (23), truncamento (3), juncao (2), escopo (2), granularidade (2), rotulo (1), agregacao (1), filtro (1).

- **GT087 · Partially Correct** — Qual a evolução anual da taxa de mortalidade por UF de residência do paciente (MA e RS), considerando o ano de internação? A resposta informa corretamente que o RS teve taxa maior que o MA em todos os anos, além dos valores de 2008 e 2025 e dos picos de 2021. Porém, omite as taxas dos demais anos, então não apresenta a evolução anual solicitada. O SQL calcula a taxa por UF e ano; embora inclua a contagem de internações e use outra ordem de colunas, as 36 linhas exibidas correspondem aos valores esperados.
- **GT115 · Partially Correct** — Para cada especialidade do leito registrada na AIH, qual hospital teve a maior receita total nominal de internações, considerando apenas hospitais com mais de 500 internações nessa especialidade? Considere todas as internações disponíveis na base. A resposta informa corretamente os hospitais e as receitas vencedoras das especialidades com receita positiva, e identifica que, em Saúde mental (longa permanência), há 183 hospitais empatados com R$ 0,00. Porém, não apresenta os nomes desses hospitais; dizer que há 133 linhas omitidas não supre o pedido de indicar qual hospital venceu em cada especialidade. A execução confirma 183 linhas no total e os valores citados. O SQL calcula as receitas por hospital e especialidade com o filtro de mais de 500 internações; porém, como
- **GT019 · Partially Correct** — Quais são os cinco municípios de residência dos pacientes com mais internações classificadas como leito obstétrico? A resposta informa corretamente São Paulo (1.854.412), Rio de Janeiro (932.469), Manaus (560.836) e Salvador (511.551), mas omite Brasília (617.964), que deveria estar entre os cinco primeiros, e inclui Fortaleza (510.286). Assim, não apresenta corretamente a lista solicitada. O SQL não trata a correspondência especial dos códigos de residência do DF, e por isso não recupera Brasília. A explicação sobre a classificação por especialidade e o período de 2008 a 2025 é compatível com as evidências disponíveis.

### agent-txt2sql-langgraph

Ocorrências por causa principal atribuída pelo juiz ou pelo estado de execução — execucao (14), filtro (7), juncao (5), truncamento (3), rotulo (3), granularidade (2), redacao (2), escopo (1).

- **GT057 · Execution Error** — Qual a menor idade registrada nas internações? (_duckdb.CatalogException) Catalog Error: Table with name internacoes does not exist!
Did you mean "internacao"?

LINE 1: EXPLAIN SELECT MIN(IDADE) AS menor_idade FROM main.internacoes;
                                                      ^
[SQL: EXPLAIN SELECT MIN(IDADE) AS menor_idade FROM main.internacoes;]
(Background on this error at: https://sqlalche.me/e/20/f405)
- **GT205 · Partially Correct** — Quais municípios do RS de residência dos pacientes têm taxa de uso de UTI acima da média estadual, considerando apenas municípios com mais de 1.000 internações de residentes? A resposta informa corretamente a média estadual (7,86%), o total de 114 municípios e destaca cinco dos municípios com maiores taxas; porém, não apresenta os demais municípios solicitados. Os percentuais citados são compatíveis com a execução, arredondados. O SQL usa VAL_UTI > 0 para identificar uso de UTI, enquanto a referência usa MARCA_UTI <> 0; essa diferença altera as contagens, por exemplo, Bagé tem 17.965 internações com UTI na execução contra 17.964 na referência. Portanto, não calcula exatamente a métrica definida p
- **GT019 · Partially Correct** — Quais são os cinco municípios de residência dos pacientes com mais internações classificadas como leito obstétrico? A resposta acerta São Paulo (1.854.412), Rio de Janeiro (932.469), Manaus (560.836) e Salvador (511.551), mas omite Brasília (617.964) e inclui Fortaleza (510.286) entre os cinco primeiros. O SQL usa uma junção direta por código de município, sem o tratamento de códigos de residência do Distrito Federal presente na referência; por isso, não calcula corretamente o ranking solicitado. A lista apresentada coincide com o resultado efetivo desse SQL, então não há alegação inventada em relação aos dados disponíveis ao sistema.

### agent_datasus

Ocorrências por causa principal atribuída pelo juiz ou pelo estado de execução — escopo (71), redacao (3), truncamento (3), agregacao (1), juncao (1), rotulo (1), filtro (1), execucao (1).

- **GT216 · Unanswered** — Qual é, de 2008 a 2023, a média móvel simples de até três anos da proporção anual de internações encerradas por óbito entre as internações de residentes no Rio Grande do Sul, agrupadas pelo ano da alta? O catálogo não calcula média móvel de proporções anuais. Portanto, não é possível atender integralmente ao pedido sem descartar essa operação.
- **GT087 · Partially Correct** — Qual a evolução anual da taxa de mortalidade por UF de residência do paciente (MA e RS), considerando o ano de internação? A resposta informa corretamente as taxas de 2008 e 2009 para MA e RS e a de 2010 para MA, mas não apresenta os demais anos e grupos solicitados; dizer que estão nos detalhes da consulta não substitui a apresentação da evolução anual. O SQL calcula a taxa por ano e UF de residência. Embora use a contagem de óbitos não nulos no denominador e não arredonde na consulta, os resultados exibidos têm contagem válida igual à base em todas as linhas, e os valores correspondem aos da referência após arredondamento a duas casas.
- **GT180 · Partially Correct** — Qual o total de internações por mês em 2023? Considere a data de internação (entrada). A resposta informa corretamente os totais de janeiro a maio, mas não apresenta os valores de junho a dezembro; dizer que estão nos detalhes da consulta não substitui os itens solicitados. O SQL calcula as internações por mês de entrada em 2023, e o resultado contém os 12 meses com os mesmos totais esperados; usar rótulos AAAA-MM em vez do número do mês é apenas uma diferença de representação.

## Recomendação e explicações arquiteturais

Recomendo health-system-chatbot como primeira opção para este banco quando a prioridade é a correção. Os dois primeiros acertaram juntos 58 perguntas. Em 10 apenas o primeiro acertou e em 7 apenas o segundo acertou. O teste pareado entre eles deu p = 0,629. Essa amostra deixa incerteza sobre qual deles venceria em outro conjunto de perguntas.

- **health-system-chatbot** obteve SQL equivalente em 91,0% das perguntas. Em 24 casos, a consulta chegou ao resultado esperado e o texto perdeu parte ou todo o crédito. Os exemplos de listas e séries incompletas apontam para a síntese textual como uma oportunidade de melhoria.
- **text-to-sql-chatbot** obteve SQL equivalente em 88,0% das perguntas. Em 24 casos, a consulta chegou ao resultado esperado e o texto perdeu parte ou todo o crédito. Os exemplos de listas e séries incompletas apontam para a síntese textual como uma oportunidade de melhoria.
- **agent-txt2sql-langgraph** registrou 14 erros de execução. Em 14, o erro cita a tabela inexistente internacoes. O inventário estático usa o nome plural e o fato do SIHRD9 usa internacao. Essa discrepância oferece uma explicação verificável para essas falhas.
- **agent_datasus** deixou 69,0% das perguntas sem resposta e teve p50 de 2,35 s. A hipótese é que o catálogo fechado e a renderização determinística contribuam, respectivamente, para a menor cobertura e o menor número de chamadas. A rodada não isolou causalmente esses efeitos.

A telemetria completa de GT197 não retornou para health-system-chatbot. Seu total de tokens e custo integrais ficam indisponíveis; as somas observadas são limites inferiores. As demais implementações tiveram uso documentado para as 100 perguntas. Os registros de execução distinguem falhas de consulta, recusas e respostas parciais.

## Limites de interpretação

O juiz semântico foi o mesmo modelo usado pelos agentes. A conferência numérica e a reexecução do SQL reduzem a dependência desse julgamento. Não houve adjudicação clínica independente. O banco, os catálogos e alguns padrões de pergunta já eram conhecidos dos projetos. O filtro de vazamento removeu correspondências detectadas com exemplos e totais explícitos, mas não estima desempenho em um banco novo. A distribuição da amostra representa o conjunto elegível após as exclusões.

Os valores de custo são estimativas de inferência, separados de faturamento, curadoria e avaliação. Execuções de referência, preparação do processo e juízo semântico não entram na latência conversacional. A concorrência simultânea no mesmo computador e o cache de prefixos do provedor afetam os tempos e o custo. [Tarifas da OpenAI](https://developers.openai.com/api/docs/pricing)

## Revisões antes da pontuação

Foram arquivadas 36 tentativas preliminares após a explicitação de recortes clínicos, unidade de contagem e escopo de rankings. As quatro implementações receberam a mesma nova redação em cada caso. O placar contém apenas os 400 registros da amostra final. Os 100 identificadores sorteados foram preservados.

A soma comum de DOUBLE variou com a ordem de acumulação em valores monetários grandes. A contraprova comparou soma compensada com soma em DECIMAL(18,2), verificou ausência de frações menores que um centavo em VAL_TOT e VAL_SP e reexecutou seis referências monetárias. Os valores foram apurados em reais nominais.
