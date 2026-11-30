# Reteste da consulta ao CID e das operações analíticas

| Resultado | Antes | Consulta prévia ao CID | Ampliação analítica | Versão final |
|---|---:|---:|---:|---:|
| Correta | 33 | 33 | 71 | 79 |
| Parcial | 7 | 10 | 4 | 6 |
| Incorreta | 3 | 3 | 5 | 2 |
| Sem resposta | 54 | 52 | 15 | 10 |
| Erro de execução | 3 | 2 | 5 | 3 |

| Grupo previamente definido | Antes | Consulta prévia ao CID | Ampliação analítica | Final | Perdas finais |
|---|---:|---:|---:|---:|---|
| originais | 18/18 | 17/18 | 18/18 | 17/18 | GT166 |
| recuperadas | 14/15 | 15/15 | 15/15 | 15/15 | Nenhuma |
| GT179 | 1/1 | 1/1 | 1/1 | 1/1 | Nenhuma |

## Correção e verificação

O planejador recebe, antes da primeira decisão, nomes oficiais e sinônimos encontrados na pergunta por correspondência de palavras normalizadas. O dicionário conserva todas as opções de termos ambíguos e privilegia o trecho mais específico. O plano tipado continua responsável pelos demais filtros, pela medida e pelo uso do diagnóstico no papel solicitado.

[Conferência numérica de GT143 e GT179](conferencia_cid_raca.json) · [Perguntas alternativas e controle de escopo](parafrases/verificacao.json)

## O que mudou após examinar a primeira rodada

A resposta passou a exibir todas as linhas devolvidas pelo banco, com aviso quando a consulta atinge o limite de 50. O catálogo passou a distinguir leitos da AIH de especialidades do CNES, verificar o perfil de idade em anos e representar, entre outros campos, UTI, diagnósticos secundários e valores profissionais. A soma monetária arredonda cada registro em centavos antes da agregação. O compilador aceita faixas de idade configuráveis, percentuais globais ou por partição, volume mínimo por grupo, rankings por partição e empates. A última revisão também normalizou pontos nos CIDs, distinguiu código e nome de leito, incorporou dicionários suplementares, tratou as regiões administrativas do DF e completou chaves de agrupamento.

## Diagnóstico individual da versão final

A auditoria apresenta para cada caso a pergunta, a resposta, a avaliação, a operação necessária e a mudança a verificar. A classificação principal abaixo conta cada ID uma vez.

| Família principal | Casos | IDs |
|---|---:|---|
| Limite de entrega | 4 | GT063, GT077, GT129, GT211 |
| Memória de execução | 3 | GT068, GT081, GT227 |
| Comparação entre agregações | 3 | GT113, GT118, GT205 |
| Comparação entre períodos | 2 | GT116, GT127 |
| Quartis e janelas | 2 | GT126, GT216 |
| Geografia e referência | 1 | GT019 |
| Granularidade da resposta | 1 | GT047 |
| População do filtro | 1 | GT111 |
| Empates e limite de entrega | 1 | GT115 |
| Interseção de rankings | 1 | GT121 |
| Terminologia do catálogo | 1 | GT166 |
| Planejamento de junções | 1 | GT210 |

[Auditoria de cada falha final, com SQL e evidências](auditoria_falhas.csv) · [Falhas da rodada que isolou o CID](../reteste_dicionario/auditoria_falhas.csv) · [Falhas da rodada de ampliação](../reteste_cobertura_analitica/auditoria_falhas.csv) · [Comparação por ID das 100 perguntas](comparacao_100.csv)

## Protocolo

A amostra de 100 IDs tem SHA-256 `851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0`. O banco tem SHA-256 `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. Cada uma das três novas rodadas executou as 100 perguntas em processos independentes com gpt-6-luna e esforço baixo. A geração recebeu a pergunta sem acesso à referência. As avaliações usaram o mesmo juiz, conferência de fidelidade e reconciliação das rodadas anteriores. As três execuções completas e seus pareceres foram preservados. Trata-se de uma amostra usada no desenvolvimento, com uma tentativa por pergunta e versão.

[Tentativas finais](attempts/agent_datasus/) · [Notas do avaliador](scores/agent_datasus/) · [Alterações de produção avaliadas](implementacao.patch)
