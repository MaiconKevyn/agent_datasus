# Reteste das operações analíticas do agent_datasus

A última execução obteve **99/100** pelo protocolo congelado. Preservou **83/83** acertos e recuperou **16/17** falhas. As respostas corretas com concordância de semântica e resultado SQL somaram **93**.

| Rodada completa | Acertos pelo protocolo | Dos 83 preservados | Das 17 recuperadas |
|---|---:|---:|---:|
| Antes | 83 | 83 | 0 |
| Operações analíticas | 96 | 82 | 14 |
| Revisão de recusas | 95 | 81 | 14 |
| Versão entregue | 99 | 83 | 16 |

## Conferência por pergunta

Os grupos históricos de 18 acertos originais e 15 recusas recuperadas mantiveram, respectivamente, 18/18 e 15/15. GT179 recebeu a classificação Correct.

| Questão com pendência na última execução | Classificação | Motivo do avaliador |
|---|---|---|
| GT051 | Incorrect | A resposta reproduz fielmente o resultado da execução, mas o SQL amplia a regra de Brasília para códigos MUNIC_RES de 530000 a 539999; a referência limita a conversão a 530000–530099. Com isso, Brasília aparece com 2.910.843 internações e em 3º lugar, enquanto o resultado esperado é 2.134.824 e 6º lugar. O erro altera valor e ranking, portanto a lista não responde corretamente ao pedido. |

## Conferência integral dos resultados

As 17 falhas e a GT115 também foram conferidas por comparação de todas as combinações de entidades e medidas solicitadas, com multiplicidade e duas casas decimais. Nas tabelas longas, cada célula do texto foi confrontada com a linha correspondente da consulta. A auditoria normaliza espaços em torno de barras, rótulos de faixas equivalentes e descrições oficiais ou abreviadas de um mesmo CID. A equivalência refere-se aos campos identificados no CSV.

Dos 18 casos, **17/18** tiveram todas as linhas requeridas equivalentes. Em 0 casos a conferência integral encontrou resposta completa onde o juiz não deu acerto (nenhum). Somar somente esses casos aos acertos oficiais dá 99/100. O parecer oficial de cada execução foi preservado.

- GT063 entregou 130 linhas. 130 coincidem com a referência nos campos conferidos.
- GT077 entregou 5588 linhas. 5588 coincidem com a referência nos campos conferidos.
- GT115 entregou 183 linhas. 183 coincidem com a referência nos campos conferidos.
- GT129 entregou 8571 linhas. 8571 coincidem com a referência nos campos conferidos.
- GT205 entregou 114 linhas. 114 coincidem com a referência nos campos conferidos.
- GT211 entregou 105 linhas. 105 coincidem com a referência nos campos conferidos.

Na GT051, nove dos dez pares município/UF e contagem coincidem. A regra que a GT019 exige atribui todo o intervalo 530000–539999 a Brasília. A GT051 considera apenas 530000–530099. No banco, as duas definições produzem 2.910.843 e 2.134.824 AIHs, respectivamente. O agente mantém a primeira definição de forma consistente. [Contraprova dos dados](../reteste_cid_cobertura/contraprovas_dados.json)

## Implementação e controles

O compilador combina agregações para calcular diferenças entre períodos, referências ponderadas antes dos cortes de volume, interseções de rankings, quantis e médias móveis. Nos extremos por grupo, empates preservam todos os líderes, salvo desempate solicitado. Contagens distintas particionam as chaves de AIH em faixas mutuamente exclusivas antes de consolidar os resultados. A amostragem escolhe somente as fronteiras. Cada registro participa do cálculo exato.

A interface pagina 50 linhas por vez. A resposta e o resultado estruturado admitem até 30.000 grupos por padrão e sinalizam truncamento. Uma listagem de valores distintos respeita marcadores de ausência. O agente consulta as medidas, tabelas e dimensões do catálogo antes de manter uma recusa com evidência de que a pergunta pode ser atendida.

Foram executados 51 testes locais. A navegação entre páginas foi verificada no Chrome com a resposta de 8.571 códigos.

## Protocolo e artefatos

As três rodadas completas repetiram os 100 IDs com o modelo gpt-6-luna em sessões independentes, a mesma base em modo somente leitura e o mesmo juiz. Amostra SHA-256 `851fa0290ffb57f1f7812432410fb377763426aae5ff5d4b69caf1247a8103d0`. Banco SHA-256 `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. A amostra foi usada durante o desenvolvimento. Cada rodada contém uma resposta nova por pergunta.

[Comparação das 100](comparacao_100.csv) · [Auditoria dos 18 casos](conferencia_18.csv) · [Tentativas](attempts/agent_datasus/) · [Pareceres do protocolo](scores/agent_datasus/) · [Código executado](datasus-avaliado.tar.gz)
