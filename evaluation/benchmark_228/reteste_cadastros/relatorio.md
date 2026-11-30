# Reteste dos filtros e cadastros do agent_datasus

Das 69 perguntas antes sem resposta, 15 receberam resposta integralmente correta. Dos 18 acertos originais, 16 continuaram corretos. A acurácia geral passou de 18/100 para 31/100.

## Transições nas mesmas 100 perguntas

| Antes / depois | Correta | Parcial | Incorreta | Sem resposta | Erro de execução | Total antes |
|---|---:|---:|---:|---:|---:|---:|
| Correta | 16 | 1 | 0 | 1 | 0 | 18 |
| Parcial | 0 | 7 | 1 | 3 | 0 | 11 |
| Incorreta | 0 | 0 | 1 | 0 | 0 | 1 |
| Sem resposta | 15 | 3 | 0 | 51 | 0 | 69 |
| Erro de execução | 0 | 0 | 0 | 0 | 1 | 1 |
| Total depois | 31 | 11 | 2 | 55 | 1 | 100 |

## Casos de interesse

Recusas convertidas em corretas — GT009, GT014, GT015, GT031, GT032, GT055, GT094, GT095, GT096, GT097, GT103, GT139, GT143, GT154, GT160.

Acertos originais que mudaram de classe — GT072, GT101.

**Cadastros** — GT009 (Correta), GT015 (Correta), GT031 (Correta), GT032 (Correta), GT094 (Correta), GT095 (Correta), GT096 (Correta), GT097 (Correta), GT103 (Correta).

**Filtros** — GT014 (Correta), GT055 (Correta), GT143 (Correta), GT154 (Correta), GT160 (Correta), GT179 (Parcial).

**GT101** — Qual foi o maior número de dias de permanência registrado em uma internação?

O esquema não permite calcular o maior número de dias de permanência de uma internação: dias é uma dimensão agrupável, mas não há uma medida de máximo de dias.

**GT072** — Qual o total de internações de residentes no Maranhão e no Rio Grande do Sul, considerando o estado de residência do paciente?

O texto informa corretamente o total combinado dos dois estados: 7.794.187 + 13.478.037 = 21.272.224 internações. Porém, omite os totais separados por estado, que são solicitados na consulta de referência. O SQL também agrega MA e RS em uma única linha, em vez de calcular um total para cada UF.

## Leitura das transições

GT139 também foi recuperada pelo filtro de categorias CID. O intervalo J12 a J18 retornou 11.591.052 internações por pneumonia. Esse caso estava fora do grupo inicial dos 15 alvos. Em GT179 o plano agrupou pela presença de raça/cor identificada e entregou uma taxa global de 4,31%. A referência exigia uma taxa para cada categoria de raça/cor.

Em GT072 a pergunta usa o singular “total” para residentes no Maranhão e no Rio Grande do Sul. O novo plano retornou a soma correta de 21.272.224. A referência congelada requer os dois valores por UF, apresentados separadamente na primeira execução. Em GT101 a versão inicial agrupou por dias e ordenou em ordem decrescente, obtendo o máximo de 364 dias. O novo planejamento recusou a operação.

Classificações diferentes apesar de texto idêntico nas duas rodadas — GT067 (Parcial → Incorreta).

## Método

Amostra idêntica à original, com 100 IDs únicos e SHA-256 851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0. O SHA-256 do DuckDB coincide com o da rodada original. Uma execução nova por pergunta, conversa e processo independentes, gpt-6-luna com esforço baixo. Foram usadas quatro sessões paralelas do agent_datasus. Na primeira rodada as quatro sessões paralelas eram uma de cada agente. Os agentes receberam somente a pergunta e um identificador opaco. O juiz cego utilizou a mesma rubrica, com reexecução do SQL, conferência de fidelidade e reconciliação das divergências previstas no protocolo.

A cobertura conta respostas corretas, parciais e incorretas. A acurácia geral considera as 100 perguntas. A amostra foi usada no diagnóstico que orientou o desenvolvimento. A variação entre execuções do planejador e do juiz pode contribuir para as transições.

[Comparação pareada com respostas e justificativas](comparacao_100.csv) · [Execuções](attempts/agent_datasus/) · [Avaliações](scores/agent_datasus/) · [Mudanças de produção avaliadas](implementacao.patch)
