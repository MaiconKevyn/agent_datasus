# Reteste das 32 perguntas do SIHRD9

O agent_datasus recuperou **8/8** dos casos priorizados e preservou **20/20** acertos anteriores após a conferência integral da GT024. O juiz classificou **27/32** respostas como corretas e reconheceu 19/20 acertos anteriores. Em **26/32**, passaram ao mesmo tempo a resposta, a semântica SQL e a equivalência do resultado.

| Pergunta | Antes | Depois | Valores e resposta conferidos |
|---|---|---|---|
| GT029 | Sem resposta | Correta | Sim |
| GT061 | Sem resposta | Correta | Sim |
| GT104 | Incorreta | Correta | Sim |
| GT119 | Sem resposta | Correta | Sim |
| GT138 | Sem resposta | Correta | Sim |
| GT155 | Sem resposta | Correta | Sim |
| GT173 | Incorreta | Correta | Sim |
| GT200 | Sem resposta | Correta | Sim |

Conferência independente da GT024: o texto contém 5788 linhas de hospitais. A comparação de todos os pares de CNES e contagem com a referência passou. Considerando a conferência, ficaram preservados 20/20, com 28/32 respostas corretas. A ordem de apresentação não foi solicitada na pergunta. A tabela de evolução conserva as classificações originais do juiz.

Na GT119, o gabarito define lançamento como cobrança positiva. A tabela de referência contém 22 combinações de especialidade e sexo. A conferência por grupo confronta os valores publicados para essas combinações com o gabarito. A saída também pode informar o efeito de incluir valores zero. Os pareceres originais do juiz estão preservados.

## Evolução entre versões

| Versão | Respostas corretas | Casos-alvo recuperados | Acertos anteriores preservados |
|---|---:|---:|---:|
| Original | 20/32 | 0/8 | 20/20 |
| Catálogo e granularidade | 26/32 | 7/8 | 19/20 |
| Vinculação de campos monetários e extremos de idade | 27/32 | 7/8 | 20/20 |
| Médias com e sem cobrança | 27/32 | 8/8 | 19/20 |
| Versão entregue | 27/32 | 8/8 | 19/20 |

Cada rodada foi feita após uma alteração de código. Foram mantidas as mesmas perguntas, o gabarito, o banco SIHRD9 e gpt-6-luna. Uma sessão nova por pergunta. Erros e recusas ficaram no denominador. Esta amostra foi usada no desenvolvimento.

## Implementação

O catálogo passa a distinguir o valor monetário de cada componente por AIH, sua média e a média condicional a cobranças positivas. O compilador vincula comparadores estritos aos parâmetros tipados. O vocabulário também identifica modalidades de UTI pelo cadastro e preserva a distinção entre uso e cobrança. A seleção de planos usa a granularidade registrada, períodos civis e a hierarquia de nomes do dicionário CID. Um lugar já vinculado explicitamente à residência ou ao estabelecimento pode voltar ao planejamento com esse recorte.

Os 64 testes locais passaram. 4/4 perguntas alternativas reproduziram o resultado de SQL independente no texto e nos dados devolvidos. Os controles variam o componente financeiro, os limites decimais, a inclusão de zeros e o campo e ano da data.

Perguntas ainda sem crédito integral: GT024, GT122, GT223, GT229, GT234.

SHA-256 da amostra: `1fe47fe0b6d73a626830f8129be71854d2a54d20d5114b5a3c103d36098f22f4`.

[Comparação das 32 por ID](comparacao_32.csv) · [Resultados consolidados](resumo.json) · [Controles](controles/verificacao.json) · [Código avaliado](datasus-avaliado.tar.gz) · [Tentativas](attempts/agent_datasus) · [Pareceres](scores/agent_datasus).
