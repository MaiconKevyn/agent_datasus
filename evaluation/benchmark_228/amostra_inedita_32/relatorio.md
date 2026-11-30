# Quatro agentes em 32 perguntas inéditas do SIHRD9

O text-to-sql-chatbot obteve 32 respostas corretas, seguido pelo health-system-chatbot (31), agent-txt2sql-langgraph (28) e agent_datasus (17). O agent_datasus recusou 12 perguntas respondíveis. O text-to-sql-chatbot respondeu corretamente a todas as 12.

| Agente | Respostas corretas | Resultado SQL equivalente | Recusas explícitas | Parciais | Incorretas | Erros de execução ou planejamento |
|---|---:|---:|---:|---:|---:|---:|
| text-to-sql-chatbot | 32/32 (100%) | 32/32 (100%) | 0 | 0 | 0 | 0 |
| health-system-chatbot | 31/32 (96,9%) | 31/32 (96,9%) | 1 | 0 | 0 | 0 |
| agent-txt2sql-langgraph | 28/32 (87,5%) | 28/32 (87,5%) | 0 | 0 | 2 | 2 |
| agent_datasus | 17/32 (53,1%) | 16/32 (50%) | 12 | 1 | 1 | 1 |

## Onde os resultados divergiram

- Das 19 respostas substantivas do agent_datasus, 17 foram inteiramente corretas (89,5%). A diferença de 15 acertos para o líder se decompõe em 12 recusas, uma resposta parcial, uma incorreta e um erro de validação do plano.
- Em NI05, a pergunta sobre pelo menos três diárias de acompanhante tinha resposta de 2.336.293 AIHs. Em NI07, a mediana de permanência da população pedida era de nove dias. O agent_datasus recusou ambas. Em NI15, NI28 e NI31, a justificativa para a recusa foi o critério secundário de desempate do ranking.
- Em NI08, o agent_datasus comparou a mortalidade com UTI com a mortalidade do conjunto. A pergunta exigia a diferença em pontos percentuais entre os grupos com e sem UTI. Em NI20, o agente apresentou parte dos códigos sem entregar o ranking dos quatro mais frequentes. Em NI14, a validação do plano falhou ao comparar município de residência e do hospital.
- Em NI16, o agent_datasus entregou corretamente 12,14% para o fluxo Goiás–DF. Seu SQL retornou uma distribuição por UF com o valor do DF entre várias linhas. O texto recebeu crédito e a tabela SQL divergiu do resultado escalar pedido.
- A única recusa do health-system-chatbot ocorreu em NI22, sobre CNES de Santa Catarina com gestão de código 2. A referência retornou 175 estabelecimentos. O agente LangGraph concluiu 30 execuções, com dois erros envolvendo o nome da tabela internação. Em NI26, ele perdeu o zero inicial do prefixo de procedimento e informou zero em vez de 4.134.900 AIHs.

## Seleção e validação

As 32 perguntas foram redigidas para esta rodada a partir do dicionário do SIHRD9. Foram definidas quatro por área — produção, assistência, financeiro, território, diagnóstico, cadastro, procedimentos e indicadores. A seleção foi intencional e todas as perguntas são respondíveis. A amostra inclui pedidos de uma contagem e análises compostas, como razões entre somas e diferenças entre taxas. As referências têm de uma a cinco linhas, o que permite avaliá-las integralmente.

A auditoria comparou os enunciados a 421 formulações históricas distintas e procurou coincidências integrais em 351 arquivos de código, documentação, testes e catálogos dos quatro agentes. Não houve coincidência após normalizar caixa, acentos e pontuação. Há conceitos e estruturas de consulta em comum com perguntas anteriores. A auditoria cobre o histórico local inspecionado; treinamento prévio do modelo e uso em ambientes externos estão fora do seu alcance. [Enunciados e SQL de referência](perguntas.tsv) · [Sobreposição textual e enunciado histórico mais próximo](controle_exposicao.json)

As 32 consultas de referência foram executadas antes de iniciar as tentativas, e os enunciados, SQLs e resultados esperados foram congelados por hash. Uma segunda formulação SQL para cada referência reproduziu integralmente os 32 resultados. O SHA-256 do banco é o mesmo da comparação anterior. [Amostra congelada](amostra.json) · [Hashes da rodada](congelamento.json) · [Contraprovas SQL](contraprova.json)

## Protocolo e interpretação

Cada um dos quatro agentes recebeu somente a pergunta além de seu contexto nativo. Foram usadas sessões independentes, o mesmo banco DuckDB somente leitura, gpt-6-luna e o mesmo adaptador e avaliador da rodada anterior. As 128 tentativas foram geradas nesta rodada. O registro de todas as chamadas bem-sucedidas confirmou o modelo servido. Os hashes dos arquivos monitorados nos quatro repositórios foram conferidos antes e depois. [Versões](versions.json) · [Registro da execução](execucao.log)

A acurácia dá um ponto por resposta classificada como integralmente correta pelo juiz cego, com reexecução de SQL e revisão de fidelidade. A equivalência compara o resultado obtido pelo SQL com entidades e valores da referência neste banco. Nesta rodada, todos os casos aceitos como equivalentes também passaram no comparador tabular direto. As recusas usam o estado nativo de recusa. Não houve pedidos de esclarecimento. Todas as taxas na tabela usam as 32 perguntas como denominador.

O juízo auxiliar de semântica do SQL é mais sensível a interpretações do avaliador. Por exemplo, em NI26 ele penalizou o uso de COUNT(*) sobre internações selecionadas por existência, embora o banco documente uma linha por AIH. O SQL reexecutado e a resposta do text-to-sql-chatbot passaram nessa pergunta. A coluna de semântica em [métricas completas](metricas.csv) preserva o parecer automático.

Na comparação pareada entre o text-to-sql-chatbot e o agent_datasus, ambos acertaram as mesmas 17 perguntas e só o primeiro acertou as 15 restantes. Entre os dois primeiros colocados, só NI22 os separou. Houve uma execução por pergunta e agente. A liderança observada se restringe a este banco e a esta seleção de intenções, sem estimar a frequência delas no tráfego real. [Resultados e pareceres por pergunta](por_pergunta.csv) · [Pares discordantes e testes exatos de McNemar](pares.csv) · [Resultados por categoria](categorias.csv)
