# Avaliação do chat DATASUS

Execuções locais em 28/11/2026, com DuckDB 1.5.4, o banco de SHA-256 registrado nas [referências](referencias.json) e o modelo `gpt-6-luna` configurado no arquivo de ambiente. Cada rodada fez chamadas reais à API. O relatório distingue o primeiro contato com casos reservados das repetições após ajustes.

## Desenho

Foram validados 32 casos distintos. As quatro perguntas de desenvolvimento, os vinte casos do conjunto principal e as oito perguntas novas da reserva final estão em [cases.py](cases.py). A reserva final foi definida após congelar a versão entregue. Nenhuma pergunta, resposta ou consulta de referência foi incluída no prompt. Os conjuntos foram elaborados para exercitar capacidades e falhas específicas. Não foram sorteados de conversas reais.

Cada caso tem categoria, pergunta, interpretação, comportamento esperado e método de validação. Para os 22 casos com SQL de referência, duas consultas independentes foram executadas no arquivo real. Por exemplo, a contagem de AIHs de residentes em MG foi verificada tanto por semijunção de códigos municipais como por junção e contagem de chaves. O caso de procedimentos usou uma agregação por chave para conferir a contagem distinta. Os demais casos foram validados por inspeção de esquema, cobertura ou insuficiência metodológica. Nenhuma referência ficou pendente. O executor exclui referências marcadas como pendentes.

## Métodos e denominadores

- **Execução válida** é o número de questões que exigiam consulta e receberam um SELECT executado com sucesso, dividido pelo total de questões que exigiam consulta. Uma abstenção indevida conta como falha. Entre os SELECTs efetivamente emitidos nas rodadas descritas abaixo, todos executaram.
- **Acurácia do SQL** compara a projeção analítica do SQL efetivamente reexecutado no arquivo real com as linhas da referência. Não se compara o texto do SQL. Colunas técnicas de suporte ficam fora da projeção. Chaves de resultado são alinhadas quando disponíveis, com ordem da projeção como alternativa. A comparação preserva multiplicidades e só exige ordem de linhas em rankings. NULL só equivale a NULL. Inteiros são exatos. Para ponto flutuante, as tolerâncias são absoluta de 0,000001 e relativa de 0,000000001.
- **Correção semântica** exige que o SQL também concorde com a referência em uma [base artificial de contraprova](contraprova.sql), que varia datas de entrada e saída, UFs de residência e hospital, multiplicidade dos procedimentos, nulos e códigos sem descrição. A inspeção complementar dos SQLs, parâmetros e textos foi realizada pelo agente de desenvolvimento. Não houve avaliador humano independente. Uma contraprova finita pode aceitar operações diferentes que coincidem nos dados testados.
- **Fidelidade** compara as linhas expostas ao usuário com nova execução no banco real. Verifica, no texto, os rótulos e valores das linhas resumidas, aceitando arredondamento de até meio centésimo. Nas consultas sem linhas ou com medida nula verifica a mensagem compatível. O denominador inclui apenas respostas com SQL executado. Contexto narrativo e mensagens livres também foram lidos separadamente.
- **Incerteza** verifica a ação esperada e, quando aplicável, o conteúdo do esclarecimento ou da abstenção. Inclui casos de falta de cobertura, ambiguidade, insuficiência e ausência de linhas. Zero válido integra a métrica de resultado SQL. A inspeção de termos é um teste restrito. O teste local com falha técnica usa conexão ao modelo simulada e erro real de DuckDB, fora das métricas de acurácia das rodadas.
- **Latência** vai do envio por HTTP ao recebimento integral do JSON local. Inclui rede até a OpenAI, planejamento, SQL e renderização da resposta na API. A validação das referências e o tempo de pintar os pixels no navegador ficam fora. O serviço mede modelo, validação/execução SQL e processamento restante. O runner interpola percentis linearmente. As rodadas sequenciais medem um serviço iniciado e um usuário, sem teste de carga.

## Resultados observados

| Métrica | Principal, primeiro uso (20) | Reteste dos mesmos casos (20) | Reserva nova, versão entregue (8) |
|---|---:|---:|---:|
| Execução válida nas questões com SQL previsto | 14/15 | 14/15 | 5/5 |
| Resultado SQL igual à referência real | 14/15 | 14/15 | 5/5 |
| Semântica na base de contraprova | 14/15 | 14/15 | 5/5 |
| Fidelidade do texto e das células para respostas com SQL | 14/14 | 14/14 | 5/5 |
| Tratamento da incerteza | 7/7 | 7/7 | 3/3 |
| Estado esperado da resposta | 19/20 | 19/20 | 8/8 |
| Latência HTTP p50 / p95 | 2,25 / 3,66 s | 2,04 / 2,70 s | 1,86 / 2,46 s |
| Modelo p50 / p95 | 1,96 / 2,48 s | 1,97 / 2,29 s | 1,78 / 2,17 s |
| SQL e validação p50 / p95, todas as perguntas | 181 / 1.624 ms | 87 / 494 ms | 105 / 407 ms |
| Processamento restante na API p50 / p95 | 0,10 / 0,27 ms | 0,09 / 0,15 ms | 0,10 / 0,18 ms |
| Chamadas ao modelo por pergunta, média e máximo | 1 e 1 | 1 e 1 | 1 e 1 |

Os percentis de SQL incluem zeros quando não houve execução. Os percentis de componentes não são aditivos. A reserva de oito perguntas é pequena, especialmente para estimar latência de cauda. Os arquivos [primeira rodada](final.json), [reteste](regressao.json), [reserva](reserva.json) e [auditoria determinística](auditoria.json) preservam as medições por pergunta.

## Erros, ajustes e limites remanescentes

1. No desenvolvimento, D04 explicou corretamente a falta de identificador de pessoa, mas emitiu o estado de evidência insuficiente. Depois de explicitar a distinção entre ausência de campo e insuficiência para inferência, a rodada de quatro perguntas passou de três para quatro estados corretos. [Antes](dev.json) e [depois](dev-revisado.json).
2. Na primeira rodada principal, F14 recusou uma taxa de óbito porque a medida usa AIHs com desfecho conhecido. No arquivo avaliado, MORTE está preenchido em todas as linhas. O serviço passou a verificar esse fato na abertura do arquivo e a informá-lo ao planejador quando válido. No reteste, a resposta foi 3,81 óbitos por 100 AIHs com entrada em 2012, sustentada pelo banco.
3. Em F05, a primeira resposta apresentou corretamente a média e o filtro por saída, mas o contexto exibiu a cobertura temporal da entrada. Os extremos de cobertura são iguais neste arquivo. A versão seguinte indica explicitamente a cobertura do eixo temporal usado na pergunta. A checagem numérica de fidelidade, sozinha, não detectava esse problema da legenda.
4. F01, F02 e F05 gastaram 1.589, 1.605 e 1.984 ms na etapa SQL da primeira rodada. A comparação mensal convertia datas em texto para cada linha. A versão seguinte vinculou início e fim do mês como parâmetros DATE, preservando meses bissextos e a semântica inclusiva. Os mesmos três resultados passaram a custar 78, 95 e 321 ms. A mediana de tempo do modelo continuou perto de dois segundos. A resposta construída localmente, o catálogo/JSON Schema reutilizados e a seleção das junções necessárias evitam chamadas ou trabalho extras. A diferença entre rodadas inclui variação de rede e de cache.
5. No reteste principal, F04 pediu residência ou hospital em uma comparação anual sem geografia. A primeira rodada havia respondido corretamente. A regra geográfica foi restringida a perguntas que solicitam um lugar. No [teste direcionado da versão entregue](reteste-f04.json), o modelo produziu um plano que falhou na validação mesmo após uma correção. A aplicação devolveu erro técnico. Não foi possível estabelecer, a partir do registro, qual campo do segundo plano causou a falha. Esse teste direcionado consumiu duas chamadas e fica fora das taxas e latências das rodadas da tabela. A comparação temporal R02 funcionou na reserva nova. A instabilidade de interpretação continua sendo uma limitação.
6. A contraprova varia os dados de forma determinística, mas cobre apenas uma parte do espaço de consultas. Resultados em uma amostra pequena não estimam a taxa de acerto em produção. Rótulos textuais, nomes homônimos, pedidos compostos e seguimentos longos exigem atenção. Um erro que preserve valores coincidentes nas duas bases pode passar. O histórico se limita a três turnos. Não foi avaliada concorrência multiusuário.

## Demonstração de ponta a ponta

| Situação exercitada | Resultado observado |
|---|---|
| Chrome, entrada em 01/01/2008 e seguimento “E no dia seguinte?” | 53.995 e 32.150 AIHs. O teste confrontou as duas respostas com consultas independentes, abriu os detalhes SQL e reiniciou o chat em viewport móvel. [Captura](../docs/chat.png). |
| F09, procedimentos com prefixo 04 | 83.789.127 vínculos e 83.789.124 AIHs distintas. |
| F11, F12 e F13 | Zero óbitos infantis informados em Abatiá, valor de leitos ausente em Abadia de Goiás e nenhum registro para a combinação de filtros do CID literal solicitado. |
| R04, leitos informados em Goiás em 2021 | 9.251 leitos. A resposta indicou que há registros municipais sem quantidade informada. |
| R06 e R07 | Explicação de que a saturação de oxigênio não consta no extrato e esclarecimento sobre residência ou hospital em Santa Catarina. |

Os 12 testes locais exercitam a conexão somente leitura, bloqueios do compilador, parâmetros, limite após agregação, zero, população vazia, nulos, desambiguação, contexto, prazo SQL, reparo limitado e falhas técnicas. O teste real em Chrome é adicional. Os comandos estão no [README](../README.md).
