# O que o extrato mede

O arquivo DuckDB avaliado tem 30.770.999.296 bytes. Seu SHA-256 é `986f30eee8ed0da9bbaa1053111d63c8d515d1d5c320bba417b8c4b9fac43660`. O [inventário reproduzível](perfil.json) contém os nomes e tipos das colunas das 37 tabelas do esquema principal, as chaves declaradas, os SQLs de perfil e os resultados agregados. Há outras 246 tabelas no esquema de auditoria dbt. Os dicionários suplementares de CID e procedimento completam as chaves ausentes das respectivas dimensões principais quando disponíveis. As tabelas de estágio e auditoria ficam fora do catálogo.

| Relação | Chave e granularidade | Uso |
|---|---|---|
| internacao | N_AIH, BIGINT, chave primária. 211.824.495 autorizações | Contagem de internações como AIHs, óbitos registrados, permanência e valores. Uma pessoa pode ter várias autorizações. Não existe uma chave de pessoa validada. |
| internacao_procedimento | id_atendimento, UBIGINT, chave primária. 216.161.697 vínculos, 211.824.495 N_AIH distintas | A chave identifica a linha de associação. Para AIHs com um procedimento, contar N_AIH distintas. Somar valores da internação após expandir essa ponte repetiria AIHs. |
| procedimentos, cid | PROC_REA e CID são chaves VARCHAR | Códigos como texto, inclusive zeros iniciais. O capítulo vem de DS_CAPITULO, pelo diagnóstico principal. |
| hospital | CNES, VARCHAR, chave primária | Cada registro de hospital usado se liga ao município do estabelecimento por MUNIC_MOV. Não há histórico de mudanças do estabelecimento no catálogo. |
| municipios | CO_MUNICIPIO_6D, INTEGER, chave primária | MUNIC_RES é residência. MUNIC_MOV é local do hospital. Nomes de municípios se repetem entre UFs. Para o município e a UF de residência, o agente agrupa os códigos 530000–539999 em Brasília. A dimensão codigo_res preserva o código bruto. A definição municipal do SIH aplica a conversão territorial a MUNIC_RES. [Definição do SIH por residência](https://tabnet.datasus.gov.br/cgi/sih/cnv/nrdf.def) e [tabela de conversão do DF](https://tabnet.datasus.gov.br/cgi/territorio/DF_municip.cnv). |
| socioeconomico | (CO_MUNICIPIO_6D, NU_ANO), chave primária composta | 77.965 registros de 5.570 municípios. População, leitos, médicos, nascidos vivos e óbitos têm unidade municipal anual. Nenhum indicador municipal é replicado sobre linhas de AIH. |
| sexo, raca_cor, car_int, especialidade | Chaves numéricas de dicionário | Sexo, raça/cor e caráter usam as chaves do fato. A tabela especialidade descreve o cadastro CNES. Para leitos, o agente traduz internacao.ESPEC pelo domínio da AIH. |
| tempo, demais dimensões | Datas, ocupações, etnias e outros cadastros no inventário | O agente só utiliza dimensões com semântica implementada em seu catálogo. |

## Cobertura e unidades

- DT_INTER e DT_SAIDA são DATE. Ambas vão de 01/01/2008 a 31/12/2025. O período padrão é de entrada. A pergunta pode selecionar saídas. O ano de competência não está disponível no catálogo. A presença de registros em um ano não garante completude epidemiológica ou administrativa.
- MORTE é booleano. A mortalidade hospitalar calculada é o percentual de AIHs com óbito entre aquelas com desfecho informado. Mede o desfecho registrado na internação.
- DIAS_PERM é SMALLINT, observado entre 0 e 364 dias. VAL_TOT é DOUBLE e representa o valor da AIH em reais. O extrato não permite inferir custo econômico real, inflação ou gasto de uma pessoa. A documentação do SIH identifica as datas, os dias de permanência e o valor pago. [Manual do Ministério da Saúde](https://bvsms.saude.gov.br/bvs/publicacoes/orienta_ambula.pdf) e [notas técnicas da Secretaria Municipal da Saúde de São Paulo](https://prefeitura.sp.gov.br/web/saude/w/tabnet/6477).
- Neste SIHRD9, IDADE contém anos completos e COD_IDADE preserva a unidade de origem. O perfil observado de IDADE por COD_IDADE foi 0→0, 2→0, 3→0–1, 4→1–99 e 5→100–129. O agente verifica a compatibilidade antes de calcular estatísticas e faixas. O dicionário CID local vincula nomes e sinônimos verificados a códigos antes do planejamento.
- Os indicadores municipais têm registros em 2008, 2009, de 2011 a 2021, e em 2024. A quantidade de municípios por ano varia. Há 28.697 registros município-ano sem quantidade de leitos. Um leito ausente não equivale a zero. O catálogo exige um ano ou uma série agrupada por ano para somar os indicadores.
- Sexo tem códigos 1 (Masculino), 2 e 3 (Feminino) no dicionário. Apenas 1 e 3 aparecem nas internações. O código 99 de raça/cor aparece em 48.509.476 AIHs e não possui descrição nesse dicionário. O agente conserva o grupo sem descrição.
- Não se encontraram nulos em DT_INTER, DT_SAIDA, DIAS_PERM, MORTE ou VAL_TOT. DIAG_SECUN contém 67.060.229 strings vazias. A presença de diagnóstico secundário considera DIAG_SECUN e DIAGSEC1 a DIAGSEC9, descartando vazios e o marcador 0000.

## Relacionamentos observados

Todos os vínculos de procedimentos encontram a AIH correspondente. Há 53.573 vínculos sem descrição de procedimento e 2.732 AIHs sem correspondência do diagnóstico principal no cadastro de CID. Todas as AIHs encontram um hospital. Há 23 hospitais sem município correspondente e 1.262.450 AIHs sem correspondência municipal de residência. As junções com dicionários usam LEFT JOIN. Um filtro nominal por UF exige correspondência e exclui os registros de local desconhecido.

O total contempla registros de residentes nas 27 UFs e registros de localização desconhecida. As contagens referem-se ao extrato configurado. Não foi verificada a completude contra a produção nacional publicada nem a origem de cada transformação do arquivo.

## Nomes dos diagnósticos

O banco contém 14.253 chaves em `cid`. A coluna `DESCRICAO` usa rótulos abreviados. A aplicação associa cada CID retornado à coluna `DESCRICAO` das categorias e subcategorias da CID-10 em português, edição 2008 do DATASUS. O ZIP é instalado localmente com `python -m datasus.cid10` e a aplicação confere seu SHA-256 antes de utilizá-lo. As perguntas de chat não fazem requisições ao dicionário remoto. [Distribuição oficial do DATASUS](http://www2.datasus.gov.br/cid10/V2008/downloads/CID10CSV.zip).

No extrato avaliado, 14.227 das 14.253 chaves do cadastro local aparecem nessa edição. Para as outras 26, a aplicação apresenta a descrição abreviada do banco e identifica a fonte. Um código ausente nas duas fontes mantém a própria linha e a indicação de descrição indisponível. A correspondência é exata por código. Os nomes são acrescentados depois da agregação, inclusive quando dois códigos têm o mesmo nome. A comparação por diagnóstico principal em AIHs com óbito mede frequência do diagnóstico registrado na internação.
