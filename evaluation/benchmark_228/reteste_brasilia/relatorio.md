# Reteste do agent_datasus com o gabarito municipal do DATASUS

**96/100 respostas corretas; 95/99 acertos anteriores preservados.** A GT051 recebeu a classificação Correct. O código do agente é o mesmo da rodada anterior.

## Regra territorial e contraprova

No SIH por residência, a dimensão Município aplica a tabela territorial ao campo MUNIC_RES. A definição nacional e a do DF consolidam em 530010 (Brasília) os intervalos 530000–530009 e 530011–539999, além do próprio 530010. A regra se aplica à tabulação municipal. O código registrado continua disponível para análises na granularidade original. [Definição SIH Brasil](https://tabnet.datasus.gov.br/cgi/sih/cnv/nrbr.def) · [Conversão Brasil](https://tabnet.datasus.gov.br/cgi/territorio/br_municip.cnv) · [Definição SIH DF](https://tabnet.datasus.gov.br/cgi/sih/cnv/nrdf.def) · [Conversão DF](https://tabnet.datasus.gov.br/cgi/territorio/DF_municip.cnv).

A conferência independente agrupou o banco pelos códigos brutos, interpretou o CNV e consolidou as contagens em Python. A GT051 antiga omitia dez dos 19 códigos observados no DF, excluindo 776.019 AIHs. Brasília passa de 2.134.824 internações (6º) a 2.910.843 (3º). Na GT019, o total de Brasília continua sendo 617.964 (3º) no recorte de leitos obstétricos. Todos os dez municípios da GT051 e os cinco da GT019 foram comparados na ordem do ranking. A resposta anterior à GT051 já coincidia com a referência corrigida. [Contagens por código](codigos_df.csv) · [Conferência dos rankings](conferencia_rankings.json).

## Resultado pareado das 100 perguntas

| Classificação | Número |
|---|---:|
| Correta | 96 |
| Incorreta | 0 |
| Parcial | 3 |
| Sem resposta | 1 |
| Erro de execução | 0 |

Em 91 perguntas, o texto foi classificado como correto e o protocolo também aprovou a semântica da SQL e a equivalência do resultado.

### Mudanças de classificação

| ID | Antes | Depois | Parecer da nova rodada |
|---|---|---|---|
| GT051 | Incorreta | Correta | A resposta apresenta os 10 municípios solicitados, com UF e total de internações, e todos os valores coincidem com os resultados esperados. Brasília aparece como município do DF, conforme solicitado. O SQL calcula a contagem por município e UF; a coluna auxiliar _base não altera os resultados pedidos. |
| GT077 | Correta | Parcial | A resposta apresenta as médias por código municipal, distingue municípios homônimos e informa 5.588 grupos; os valores exibidos são compatíveis com a execução. Porém, rotula como “Sem informação” os códigos 530020 a 530180. A verificação do catálogo indica que são regiões administrativas do DF ausentes da dimensão de municípios, não valores nulos da coluna de residência. Assim, essa identificação é enganosa e a ressalva de contexto sobre nulidade é contradita pelos dados. O SQL calcula a média agrupada por código e rótulos, preservando os homônimos; a diferença em relação à referência é de representação dos rótulos não encontrados, não das médias. |
| GT115 | Correta | Parcial | A resposta apresenta os hospitais e valores retornados pela execução e informa 183 grupos; os resultados visíveis coincidem nos principais grupos com receita positiva. Porém, o SQL agrupa por nome do hospital e CNES, enquanto a referência agrupa apenas por CNES dentro da especialidade. Essa diferença pode dividir um CNES em grupos distintos e alterar quais hospitais são classificados como vencedores, especialmente entre os empates com receita zero. A prévia truncada não permite confirmar todos os itens listados contra a referência. |
| GT165 | Correta | Sem resposta | A tabela socioeconômica não está disponível no catálogo. Há um indicador municipal de maior PIB per capita observado, mas não é possível confirmar que corresponda à tabela ou definição solicitada. |
| GT221 | Correta | Parcial | A resposta apresenta cinco hospitais, mas o pedido exige os cinco primeiros de cada estado, dez no total. Os cinco listados e seus valores correspondem à execução: três do MA e dois do RS. O SQL, porém, seleciona hospitais acima da taxa média estadual e aplica um limite global de cinco, em vez de ranquear e retornar cinco por estado. |

### Mudança de nota com resposta idêntica

A comparação integral confirmou igualdade do texto, da SQL, dos parâmetros e da tabela entre as duas rodadas nos casos abaixo. A auditoria anterior já havia conferido todas as linhas da referência e do texto entregue. [Auditoria integral anterior](../reteste_operacoes_validado/conferencia_18.csv).

- GT077 teve as mesmas 5588 linhas já validadas.
- GT115 teve as mesmas 183 linhas já validadas.

Incluindo esses casos conferidos, 98/100 respostas estão corretas e 97/99 acertos anteriores foram preservados. A classificação do protocolo continua registrada separadamente.

## Reprodução

A amostra tem os mesmos 100 IDs e enunciados, na mesma ordem, com a mesma base e uma nova sessão por pergunta. Apenas a SQL de referência e o resultado esperado da GT051 foram substituídos na amostra. O agente e o juiz usaram gpt-6-luna. A avaliação inclui as etapas de revisão e reconciliação do protocolo anterior. As diferenças entre execuções são reportadas sem combinar respostas de rodadas distintas.

No diretório desta rodada, preparar.py aplica a errata às referências congeladas. executar.py roda o benchmark e retoma tentativas existentes. Para uma execução nova, use um diretório novo sob evaluation/benchmark_228 com executar.py e amostra.json. conferir.py reproduz a comparação. Os arquivos de origem usados e os hashes da amostra e do banco estão registrados. [Fontes oficiais arquivadas](fontes/) · [Resumo e hashes](resumo.json).

[Comparação das 100](comparacao_100.csv) · [Gabarito vigente](ground_truth_revisado.json) · [Amostra](amostra.json) · [Pareceres por pergunta](scores/agent_datasus/).
