# Auditoria do resultado de 100/100 do agent_datasus

A amostra foi usada para desenvolver e avaliar o agente. O histórico local contém 18 rodadas completas com as mesmas 100 perguntas. Na última, o juiz aceitou as 100 respostas e 93 passaram simultaneamente em resposta, semântica SQL e equivalência do resultado. Uma nova execução sobre as outras 32 perguntas elegíveis do banco de avaliação deu 20 acertos (62,5%), 10 recusas ou pedidos de esclarecimento e 2 respostas incorretas. Em 19/32, os três critérios passaram juntos. As duas amostras têm composições diferentes. A diferença de 37,5 pontos não isola o efeito causal do ajuste.

## O que entrou no contexto

Conferi os arquivos de produção com o snapshot da versão avaliada. O executor inicia um processo por pergunta, passa pergunta e identificador de sessão, e chama o agente com a pergunta. O processo do avaliador lê o gabarito separadamente. O planejador recebe a pergunta, o histórico vazio, instruções, vocabulário analítico e o esquema do plano. Conforme o texto, recebe também evidências de cadastro, de dicionário ou do catálogo. A aplicação pode pedir uma segunda tentativa por validação do plano ou por compatibilidade de uma medida.

O teste local reconstruiu a primeira chamada de cada uma das 100 perguntas com o planejador real e interceptou a requisição antes do envio. Retirou a pergunta corrente do campo próprio e procurou todos os 100 enunciados e SQLs de referência completos nas instruções, no esquema e nos demais campos. A busca normalizou caixa, acentuação e pontuação. Encontrou zero cópias integrais. A busca nos arquivos Python do snapshot também encontrou zero enunciados, SQLs completos e IDs da amostra. A telemetria histórica registra modelo e uso, sem preservar os prompts enviados. A reconstrução cobre a primeira chamada. A única segunda chamada registrada foi na GT054. A busca literal não mede equivalência por paráfrases nem exposição no treinamento do modelo.

## Por que o agente acerta

O modelo escolhe fonte, medida, grupos e filtros dentro de um catálogo implementado em código. O aplicativo valida o plano, compila a consulta, executa no DuckDB e formata os valores retornados. As 100 tentativas finais registram SQL executado. As instruções modelam diretamente padrões examinados nos retestes, como raça/cor identificada, conversão de Brasília e ranking em cada UF. As correções podem beneficiar outras perguntas com a mesma estrutura. O histórico confirma que falhas dessas mesmas perguntas orientaram o desenvolvimento e a escolha da versão final.

Na GT213, a referência pede dez combinações de caráter da internação e faixa etária. A resposta trouxe as dez taxas corretas em uma tabela com 29 linhas. O juiz aceitou o texto, enquanto a semântica e a equivalência do resultado SQL foram reprovadas. Isso mostra o que a métrica textual tolera.

## Contraprova nas 32 questões fora do sorteio

Foram selecionadas todas as questões válidas ou corrigidas, elegíveis pela curadoria e ausentes das 100. A execução usou o mesmo código, modelo, banco e protocolo de classificação. Nenhuma das 32 apareceu entre as tentativas principais das 18 rodadas completas examinadas. Elas vêm da mesma coleção já revisada pela equipe, de modo que este complemento também não é uma avaliação externa cega.

- Na GT158 o agente contou corretamente 307.112 AIHs com óbito de pacientes com idade registrada igual a zero. Na GT217 identificou os nove capítulos de CID que atendiam simultaneamente aos limites de custo médio e volume.
- Na GT029 alegou que o extrato não continha o valor faturado de UTI. Uma consulta independente no DuckDB a VAL_UTI retornou R$ 4.356,36 para homens com valor positivo.
- Na GT104 confundiu valor preenchido com cobrança positiva. Entregou 211.824.495 internações. A reexecução independente confirmou 211.440.122 com VAL_SH maior que zero.
- Na GT173 retornou somente o código I21, com 20.153 internações, e omitiu subcategorias como I219, com 1.456.345. Na GT061 pediu esclarecimento sobre idade exata ou faixa etária, que o protocolo classificou como sem resposta.

Para estimar o desempenho em uso real, deve-se congelar código, prompts e catálogo antes de selecionar perguntas independentes e manter essas respostas fora do ciclo de ajustes. [Contextos reconstruídos](contextos.json) · [Resultados por pergunta](resultados_32.csv) · [Script de reconstituição](verificar_contexto.py) · [Script de avaliação](avaliar.py) · [Rodada original](../reteste_fontes_rankings_entrega/relatorio.md).
