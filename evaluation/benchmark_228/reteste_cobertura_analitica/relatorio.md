# Reteste da consulta ao CID e das operações analíticas

| Resultado | Antes | Com consulta prévia ao CID | Versão final |
|---|---:|---:|---:|
| Correta | 33 | 33 | 71 |
| Parcial | 7 | 10 | 4 |
| Incorreta | 3 | 3 | 5 |
| Sem resposta | 54 | 52 | 15 |
| Erro de execução | 3 | 2 | 5 |

| Grupo previamente definido | Antes | Com consulta prévia ao CID | Final | Perdas finais |
|---|---:|---:|---:|---|
| originais | 18/18 | 17/18 | 18/18 | Nenhuma |
| recuperadas | 14/15 | 15/15 | 15/15 | Nenhuma |
| GT179 | 1/1 | 1/1 | 1/1 | Nenhuma |

## Correção e verificação

O planejador recebe, antes da primeira decisão, nomes oficiais e sinônimos encontrados na pergunta por correspondência de palavras normalizadas. O dicionário conserva todas as opções de termos ambíguos e privilegia o trecho mais específico. O plano tipado continua responsável pelos demais filtros, pela medida e pelo uso do diagnóstico no papel solicitado.

[Conferência numérica de GT143 e GT179](conferencia_cid_raca.json) · [Perguntas alternativas e controle de escopo](parafrases/verificacao.json)

## O que mudou após examinar a primeira rodada

A resposta passou a exibir todas as linhas devolvidas pelo banco, com aviso quando a consulta atinge o limite de 50. O catálogo passou a distinguir leitos da AIH de especialidades do CNES, verificar o perfil de idade em anos e representar, entre outros campos, UTI, diagnósticos secundários e valores profissionais. A soma monetária arredonda cada registro em centavos antes da agregação. O compilador aceita faixas de idade configuráveis, percentual do total filtrado, volume mínimo por grupo, rankings por partição e empates.

## Diagnóstico individual da versão final

A auditoria apresenta para cada caso a pergunta, a resposta, a avaliação, a operação necessária e a mudança a verificar. A classificação principal abaixo conta cada ID uma vez.

| Família principal | Casos | IDs |
|---|---:|---|
| Código usado como descrição | 5 | GT027, GT089, GT114, GT197, GT225 |
| Comparação entre agregações | 4 | GT111, GT113, GT118, GT205 |
| Memória de execução | 3 | GT068, GT081, GT227 |
| Plano e identidade geográfica | 2 | GT019, GT077 |
| Terminologia do catálogo | 2 | GT047, GT213 |
| Limite de entrega | 2 | GT063, GT129 |
| Comparação entre períodos | 2 | GT116, GT127 |
| Quartis e janelas | 2 | GT126, GT216 |
| Medida indisponível | 2 | GT132, GT230 |
| Dicionários suplementares | 2 | GT174, GT210 |
| Identidade geográfica | 1 | GT051 |
| Interseção de rankings | 1 | GT121 |
| Denominador por período | 1 | GT211 |

[Auditoria de cada falha, com SQL e evidências](auditoria_falhas.csv) · [Comparação por ID das 100 perguntas](comparacao_100.csv)

## Protocolo

A amostra de 100 IDs tem SHA-256 `851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0`. O banco tem SHA-256 `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. Cada uma das duas novas rodadas executou as 100 perguntas em processos independentes com gpt-6-luna e esforço baixo. A geração recebeu a pergunta sem acesso à referência. As avaliações usaram o mesmo juiz, conferência de fidelidade e reconciliação das rodadas anteriores. As duas execuções completas e seus pareceres foram preservados. Trata-se de uma amostra usada no desenvolvimento, com uma tentativa por pergunta e versão.

[Tentativas finais](attempts/agent_datasus/) · [Notas do avaliador](scores/agent_datasus/) · [Alterações de produção avaliadas](implementacao.patch)
