# Reteste da consulta ao CID e das operações analíticas

| Resultado | Antes | Consulta prévia ao CID | Ampliação analítica | Normalização | Ausência de evento | Nulidade e DF | Versão final |
|---|---:|---:|---:|---:|---:|---:|---:|
| Correta | 33 | 33 | 71 | 79 | 83 | 82 | 83 |
| Parcial | 7 | 10 | 4 | 6 | 6 | 7 | 6 |
| Incorreta | 3 | 3 | 5 | 2 | 0 | 0 | 0 |
| Sem resposta | 54 | 52 | 15 | 10 | 8 | 8 | 8 |
| Erro de execução | 3 | 2 | 5 | 3 | 3 | 3 | 3 |

| Grupo previamente definido | Antes | Consulta prévia ao CID | Ampliação analítica | Normalização | Ausência de evento | Nulidade e DF | Final | Perdas finais |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| originais | 18/18 | 17/18 | 18/18 | 17/18 | 18/18 | 17/18 | 18/18 | Nenhuma |
| recuperadas | 14/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | Nenhuma |
| GT179 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | Nenhuma |

## Correção e verificação

O planejador recebe, antes da primeira decisão, nomes oficiais e sinônimos encontrados na pergunta por correspondência de palavras normalizadas. O dicionário conserva todas as opções de termos ambíguos e privilegia o trecho mais específico. O plano tipado continua responsável pelos demais filtros, pela medida e pelo uso do diagnóstico no papel solicitado.

[Conferência numérica de GT143 e GT179](conferencia_cid_raca.json) · [Perguntas alternativas e controle de escopo](parafrases/verificacao.json)

## O que mudou após examinar a primeira rodada

A resposta passou a exibir todas as linhas devolvidas pelo banco, com aviso quando a consulta atinge o limite de 50. O catálogo passou a distinguir leitos da AIH de especialidades do CNES, verificar o perfil de idade em anos e representar, entre outros campos, UTI, diagnósticos secundários e valores profissionais. A soma monetária arredonda cada registro em centavos antes da agregação. O compilador aceita faixas de idade configuráveis, percentuais globais ou por partição, volume mínimo por grupo, rankings por partição e empates. Outra revisão normalizou pontos nos CIDs, distinguiu código e nome de leito, incorporou dicionários suplementares, tratou as regiões administrativas do DF e completou chaves de agrupamento. A quarta iteração distinguiu ausência de código de ausência de descrição, incluiu o histórico inteiro do hospital ao verificar ausência de óbitos ou UTI, e passou a mostrar o total de contagens aditivas para grupos selecionados. A versão verificada aplica testes de nulidade à coluna monetária original e consolida a faixa 530000–539999 em Brasília para o nome e a UF de residência. O código bruto continua disponível como dimensão. A versão final inclui na contagem de hospitais o critério de ocorrência do evento, distinguindo um desfecho individual da ausência do evento no hospital inteiro.

## Diagnóstico individual da versão final

A auditoria apresenta para cada caso a pergunta, a resposta, a avaliação, a operação necessária e a mudança a verificar. A classificação principal abaixo conta cada ID uma vez.

| Família principal | Casos | IDs |
|---|---:|---|
| Limite de entrega | 4 | GT063, GT077, GT129, GT211 |
| Memória de execução | 3 | GT068, GT081, GT227 |
| Comparação entre agregações | 2 | GT113, GT205 |
| Comparação entre períodos | 2 | GT116, GT127 |
| Quartis e janelas | 2 | GT126, GT216 |
| Geografia e referência | 1 | GT051 |
| Interseção de rankings | 1 | GT121 |
| Filtro de informação presente | 1 | GT192 |
| Recusa do planejador | 1 | GT209 |

[Auditoria de cada falha final, com SQL e evidências](auditoria_falhas.csv) · [Falhas da rodada que isolou o CID](../reteste_dicionario/auditoria_falhas.csv) · [Falhas da rodada de ampliação](../reteste_cobertura_analitica/auditoria_falhas.csv) · [Falhas da rodada de normalização](../reteste_cid_final/auditoria_falhas.csv) · [Falhas da quarta rodada](../reteste_cid_estabilidade/auditoria_falhas.csv) · [Falhas da quinta rodada](../reteste_cid_verificado/auditoria_falhas.csv) · [Comparação por ID das 100 perguntas](comparacao_100.csv)

## Protocolo

A amostra de 100 IDs tem SHA-256 `851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0`. O banco tem SHA-256 `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. Cada uma das seis novas rodadas executou as 100 perguntas em processos independentes com gpt-6-luna e esforço baixo. A geração recebeu a pergunta sem acesso à referência. As avaliações usaram o mesmo juiz, conferência de fidelidade e reconciliação das rodadas anteriores. As seis execuções completas e seus pareceres foram preservados. Trata-se de uma amostra usada no desenvolvimento, com uma tentativa por pergunta e versão.

[Tentativas finais](attempts/agent_datasus/) · [Notas do avaliador](scores/agent_datasus/) · [Alterações de produção avaliadas](implementacao.patch)

## Verificações adicionais

GT143 na última versão — Internações (AIHs): 2.703.251. O parâmetro I64 foi conferido no SQL.

Em GT159, a versão anterior acertou o valor zero por coincidência. A versão atual aplica a nulidade ao valor monetário original. Um teste com AIHs de valor nulo, zero e positivo garante a distinção em outra instância.

As referências divergem na definição de Brasília. GT019 inclui a faixa 530000–539999. GT051 usa apenas 530000–530099. A diferença é de 776,019 AIHs de residência no arquivo. A aplicação usa uma única regra para o DF e preserva o código original para agrupamento quando solicitado. As classificações oficiais continuam usando os dois gabaritos congelados.

Os três SQLs de referência de deduplicação de AIHs também esgotaram a memória em uma contraprova de leitura com 2 GB de memória e até 8 GB de área temporária. Essa sondagem independente não altera a classificação das respostas.

[Contraprovas nos dados](contraprovas_dados.json) · [Contraprova dos três erros de memória](../reteste_cid_estabilidade/contraprova_memoria.json)

## Respostas corretas com ressalva sobre a SQL

A classificação principal avalia o texto entregue. Casos que acertaram o texto com ressalva de equivalência tabular ou semântica: GT115, GT185, GT213, GT221. No arquivo avaliado não há diagnóstico principal vazio ou marcador 0000, nem desfecho MORTE nulo. Essas propriedades explicam por que omitir um teste de presença do diagnóstico principal ou usar um denominador de desfechos informados pode produzir a mesma resposta nesta instância.

[Parecer e SQL de cada ressalva](ressalvas_sql.csv)

## Cobertura e estabilidade

Das 69 perguntas sem resposta no benchmark original, 54 receberam resposta correta na última execução. Os 33 acertos da versão anterior a este trabalho também foram preservados. Entre a penúltima e a última rodada, GT192 passou a parcial por incluir vínculos não informados e GT209 voltou a recusar um ranking que já havia executado. Esses movimentos mostram variação do planejamento na mesma amostra.

A maior oportunidade de cobertura envolve as sete perguntas que exigem combinar agregações, cruzar rankings ou aplicar janelas. Quatro resultados parciais têm uma barreira comum de entrega de 50 linhas. Em três perguntas, a deduplicação exata de AIHs precisa caber na memória disponível. As contagens identificam quais casos testar após cada mudança, sem presumir que serão recuperados.

Na GT115, o juiz aceitou a resposta a “qual hospital”, mas a referência preserva todos os empates. O resultado entregue teve 15 linhas para 183 da referência. Na especialidade 87 há 169 hospitais empatados em R$ 0,00. A GT213 apresentou as dez taxas pedidas, além de categorias não solicitadas. A GT185 e a GT221 reproduziram os valores esperados com diferenças na relação de hospitais e no denominador, respectivamente. Dos 83 acertos de texto, 79 passaram também nos dois critérios de SQL e de equivalência dos resultados.

## Reprodução

Para repetir a geração e a avaliação, crie uma pasta nova sob evaluation/benchmark_228, copie amostra.json e executar.py e execute o script com o Python da .venv do agent_datasus. O runner retoma tentativas já gravadas se for executado na mesma pasta. O arquivo commit_base.txt e o patch identificam o código avaliado. Os tempos de execução não foram usados para escolher os resultados.
