# Reteste das quatro operações no agent_datasus

O agente recuperou as quatro recusas e preservou os 28 acertos anteriores. A acurácia da resposta entregue passou de 28/32 (87,5%) para 32/32 (100%) após a conferência dos campos pedidos. O avaliador automático atribuiu 31 acertos e uma resposta parcial à execução final.

| Pergunta | Operação implementada | Conferência do resultado e do texto |
|---|---|---|
| GT122 | Ordenação por volume e corte pelo percentual acumulado | Os 111 procedimentos coincidem com a referência em nome, posição, volume e percentual exibido. A lista termina em 79,96%. |
| GT223 | Taxas populacionais por quantis de um indicador municipal anual | Os cinco quintis coincidem em número de municípios, AIHs, população e taxa por mil. As taxas foram 52,82, 56,24, 58,34, 61,00 e 52,67. |
| GT229 | Comparação entre campos da mesma AIH | Os dez fluxos ordenados coincidem em UF de residência, UF do hospital e volume. O primeiro é GO → DF, com 687.190 AIHs. O contexto entregue registra a cobertura parcial de 2025. |
| GT234 | Corte por percentil do conjunto filtrado antes da agregação por capítulo CID | Todos os dez capítulos, sua ordem e as contagens coincidem. O avaliador cobrou a soma dos custos que consta do SQL de referência. A pergunta usa o custo para definir a população acima do P99 e pede os capítulos com mais internações. Por esse critério, a resposta está completa. |

## Método

Foram usadas as mesmas 32 perguntas e referências do reteste anterior, com arquivos de amostra idênticos em bytes. O agente recebeu o enunciado em uma sessão nova por pergunta e consultou o SIHRD9 local. O planejamento e a avaliação utilizaram gpt-6-luna. O código executado está arquivado em [datasus-avaliado.tar.gz](datasus-avaliado.tar.gz).

O ponto de partida foi de 27 respostas classificadas automaticamente como corretas e uma (GT024) confirmada pela comparação integral de 5.788 pares de CNES e volume. Na execução final os 28 acertos anteriores foram classificados automaticamente como corretos. A conferência integral de GT024 foi repetida. A [comparação por pergunta](comparacao_32.csv) distingue o parecer automático e o resultado conferido.

A versão final executou SQL e entregou uma resposta em 32/32 perguntas. Nas classificações específicas de SQL, 30/32 passaram na equivalência de resultado do avaliador e 30/32 na correção semântica. O [resumo](resumo.json) registra o placar e as verificações dos valores publicados.

## Verificações adicionais

Nas iterações anteriores, a taxa municipal foi recusada, e houve oscilações na interpretação de ano da admissão e de trimestre civil. Um controle adicional também revelou troca do ano de alta pelo ano de entrada no cálculo acumulado. A versão final explicita as operações no catálogo, preserva a dimensão temporal expressa no pedido e permite ao planejador reconsiderar uma solicitação redundante de ano para um período civil recorrente.

Os quatro [controles com SQL independente](controles/verificacao.json) passaram, variando dimensão, indicador, escala, campos comparados, período e limiar. A suíte do projeto passou com 69 testes. As 32 perguntas orientaram o desenvolvimento. O resultado documenta a cobertura desta amostra.
