# Reteste de fontes do catálogo e rankings por grupo

A versão entregue teve **99/100** respostas corretas pelo juiz. Das 98 perguntas consideradas corretas na rodada de Brasília, **97/98** passaram no juiz desta execução e **97/98** passaram considerando também a conferência integral das tabelas. Com esse segundo critério, a versão entregue obteve **99/100**.

| Questão | Resposta nesta execução | Verificação |
|---|---|---|
| GT165 | Maior PIB per capita municipal observado (R$): 828.980.747,00. | Juiz: correta. Conferência do texto e dos dados: passou. |
| GT221 | Cinco hospitais do Maranhão e cinco do Rio Grande do Sul. UF, CNES, nome, posição e taxa conferem para todos. | Juiz: correta. Conferência do texto e dos dados: passou. |

[Comparação dos dois alvos com os valores e a ordem do gabarito](conferencia_alvos.json).

## Alterações

O planejador recebe antes da primeira decisão a correspondência entre nomes de tabelas e fontes analíticas, com as medidas e dimensões disponíveis. Essa evidência é derivada do catálogo e aceita flexões usuais do nome da fonte em português.

O agente resolve partições citadas explicitamente contra os campos do plano. Um pedido de líderes em cada grupo preserva o mínimo de internações e os filtros de elegibilidade. Se o plano acrescentar uma comparação com uma população de referência sem indicação no pedido, o agente pede a revisão do plano. Quando a comparação também é pedida, o compilador classifica os grupos elegíveis dentro de cada partição.

A primeira execução completa revelou uma perda na GT144 por igualdade literal entre o CID principal e uma categoria. Na versão entregue, uma categoria de três caracteres explicitamente nomeada se aplica às suas subcategorias. A distinção foi testada com outros códigos. Na rodada seguinte, a GT031 pediu a UF de um município único. A versão entregue consulta o cadastro para distinguir nomes únicos de homônimos antes de planejar uma busca por coordenadas.

## Resultado por rodada

| Versão | Protocolo automático | Com conferência integral | Outros 98 preservados após conferência |
|---|---:|---:|---:|
| Antes das correções | 96/100 | 98/100 | 98/98 |
| Fontes e rankings | 99/100 | 99/100 | 97/98 |
| Precisão de categorias CID | 97/100 | 99/100 | 97/98 |
| Versão entregue | 99/100 | 99/100 | 97/98 |

GT077 e GT115 integram o grupo inicial de 98 porque a auditoria anterior confirmou todas as linhas do texto e da tabela. As três rodadas novas usaram a mesma amostra, o gabarito corrigido de Brasília e sessões independentes com gpt-6-luna. O agente recebeu apenas a pergunta. As notas do juiz e as tentativas de cada rodada foram conservadas.

Na versão entregue, 95/100 passaram simultaneamente em resposta final, semântica SQL e equivalência do resultado pelo protocolo. SHA-256 da amostra: `622b73b5f50c96c8b2d470589e7d5ed8729340ed5e3027395747457127d93b31`.

## Casos com divergência de avaliação

| ID | Juiz | Conferência complementar | Justificativa do juiz |
|---|---|---|---|
| GT077 | parcial | Sem comprovação complementar de resposta integral. | A resposta apresenta médias por município e UF, e os valores visíveis coincidem com os resultados da consulta executada. Porém, não preserva integralmente a separação solicitada: a consulta agrupa pelos nomes e UFs e converte códigos do DF para Brasília, em vez de manter cada código de município de residência como chave. O resultado tem 5.570 grupos, contra 5.588 na referência; por exemplo, a referência contém grupos distintos para os códigos 530180 e 530070, sem nome/UF associados, que não aparecem separadamente na resposta. |

## Controles e reprodução

Passaram 5/6 controles com perguntas alternativas. Eles abrangem um indicador com recorte anual, dois hospitais por UF, dois hospitais no conjunto de UFs uma medida ausente na tabela conhecida e consultas por coordenadas com nome único ou homônimo. A suíte local passou em 56 testes.

[Controles alternativos](variantes/verificacao.json) · [Comparação pareada das 100](comparacao_100.csv) · [Auditoria por campo e linha](conferencia_18.csv) · [Resultados brutos](attempts/agent_datasus/) · [Pareceres](scores/agent_datasus/) · [Código da versão avaliada](datasus-avaliado.tar.gz).

Para repetir o benchmark, copie executar.py e amostra.json para um novo diretório sob evaluation/benchmark_228 e execute o script com o Python da .venv do projeto. Usar um diretório novo evita retomar tentativas já salvas.
