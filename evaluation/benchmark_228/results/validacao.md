# Validação do ground truth SIH-RD

Dos 228 itens originais, 29 tiveram SQL executável sem adaptação no arquivo SIHRD9. A aprovação para sorteio exigiu que a consulta final executasse e que a pergunta e o resultado fossem semanticamente compatíveis.

A base contém 211.824.495 AIHs. O arquivo original não possui resultados estruturados por item. Há expectativas nas notas, algumas históricas. Os valores de referência da versão revisada são as linhas efetivamente obtidas nesta execução.

| Classificação | Itens |
|---|---:|
| Valid | 7 |
| Corrected | 146 |
| Ambiguous | 15 |
| Invalid | 22 |
| Unverifiable | 38 |

Após as exclusões de amostragem, 132 itens ficaram elegíveis e 100 foram sorteados. A amostra usa seed 42, estratos conjuntos de dificuldade original e categoria, e alocação proporcional pelos maiores restos. Estratos raros podem ter zero representantes.

Cada item preserva os campos originais, a execução inicial, a referência candidata, a decisão de revisão, a confirmação quando aplicável e a execução final. Uma execução bem-sucedida em um item excluído documenta o que o SQL calculou. As fontes candidatas foram a migração local gt_sihrd9.jsonl e o SQL original. Duas verificações semânticas com gpt-6-luna examinaram os itens aprovados. As consultas novas passaram por reexecução. Os perfis do banco aferiram cardinalidade, desfechos, marcadores de UTI, procedimentos e unidades de idade.

Há 14.795.490 internações com marca de UTI e 14.890.642 com cobrança de UTI. A idade registrada neste arquivo tem mediana 39 no grupo de anos e 102 no grupo centenário. O campo VDRL informa a realização do exame. Os itens que exigiam positividade ficaram excluídos.

## Decisões por pergunta

### GT001 · Corrected

Quantas internações foram registradas no total?

Redação examinada — Quantas internações registradas há no total na base SIH-RD?

A tabela válida é `internacao`, não `internacoes`. A tabela tem uma linha por AIH encerrada; portanto, contar suas linhas responde à pergunta sobre o total de internações registradas. A redação foi ajustada para explicitar o escopo da base.

Conferência — A pergunta original e a reformulação são semanticamente equivalentes: ambas pedem a contagem total de internações registradas na base SIH-RD. `internacao` tem uma linha por AIH/internação encerrada, e `N_AIH` é único em todas as 211.824.495 linhas; portanto, `COUNT(*)` retorna corretamente o total de internações, sem joins, duplicação ou filtros adicionais.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT002 · Corrected

Quantas mortes foram registradas?

Redação examinada — Quantos óbitos foram registrados entre as internações da base?

Corrigida sigla digitada na revisão.

Expectativa na nota original — ~765k records
Execução da candidata revisada — 1 linha(s). Prévia: [[9130741]].

Conferência — A pergunta final preserva o sentido da original. `MORTE` indica óbito durante a internação, e `COUNT(*)` com `WHERE MORTE` conta as internações marcadas com óbito no escopo da base. A unidade é internação/AIH, não pessoas únicas; isso é compatível com a referência a óbitos registrados entre as internações.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT003 · Corrected

Quantos procedimentos diferentes existem cadastrados?

Redação examinada — Quantos procedimentos diferentes constam na tabela principal de procedimentos cadastrados?

Delimitado o cadastro principal. A chave PROC_REA é única nesse cadastro.

Conferência — A pergunta final preserva o sentido da original: contar quantos procedimentos distintos estão cadastrados na tabela principal `procedimentos`. Essa dimensão tem uma linha por código de procedimento e contém 5.394 linhas; portanto `COUNT(*)` retorna a contagem adequada. O SQL usa o identificador de tabela válido e não envolve joins, filtros ou períodos que alterem o escopo. A contagem se limita corretamente à tabela principal, não incluindo os códigos complementares de `procedimentos_manuais`.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT004 · Corrected

Quantos códigos CID-10 estão disponíveis?

Redação examinada — Quantos códigos CID-10 constam na tabela principal do cadastro CID?

Separado cadastro principal de códigos manuais complementares.

Conferência — A pergunta esclarecida mantém o escopo da original: contar os códigos disponíveis na tabela principal `cid`. O SQL consulta essa tabela, usa `COUNT(*)` e não introduz filtros nem joins que alterem a contagem; o resultado reportado, 14.253, corresponde ao número de linhas informado para `cid`. Não inclui `cid_manuais`, o que é coerente com o escopo explícito de «tabela principal do cadastro CID».

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT005 · Corrected

Quantos hospitais estão cadastrados?

A pergunta e a consulta correspondem ao total de estabelecimentos cadastrados na tabela `hospital`. `COUNT(*)` retorna as 7.071 linhas da dimensão, e o catálogo não indica duplicidades que invalidem essa contagem.

Conferência — A pergunta pede a contagem de hospitais cadastrados; a tabela `hospital` representa os estabelecimentos cadastrados e tem 7.071 linhas, uma por CNES. `COUNT(*)` corresponde diretamente a essa unidade de análise, sem joins, duplicação, filtros ou recortes temporais indevidos.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT006 · Corrected

Quantos municípios têm dados socioeconômicos registrados?

A consulta conta municípios distintos presentes em socioeconomico. A dimensão contém uma linha por município e ano; portanto, COUNT(DISTINCT CO_MUNICIPIO_6D) evita contar o mesmo município várias vezes. O resultado executado, 5.570, é consistente com o catálogo.

Expectativa na nota original — ~5,570 municipalities
Execução da candidata revisada — 1 linha(s). Prévia: [[5570]].

Conferência — A consulta responde diretamente à contagem de municípios distintos com ao menos um registro na tabela socioeconomico. CO_MUNICIPIO_6D é o identificador municipal adequado, e COUNT(DISTINCT ...) evita contar municípios repetidos entre anos. O resultado de 5.570 é coerente com o escopo cadastral da tabela; não há junções, filtros nem denominadores que causem perda ou duplicação.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT007 · Corrected

Quantos registros de internação em UTI existem?

Redação examinada — Quantas internações do SUS registram utilização de UTI?

A consulta candidata usa MARCA_UTI > 0, que identifica internações com utilização de UTI. VAL_UTI > 0, usado na consulta original, identifica valor de UTI faturado e não é equivalente ao registro de utilização; o catálogo informa quantidades diferentes para esses critérios. A redação foi esclarecida para refletir a intenção da consulta candidata.

Expectativa na nota original — ~1.1M records
Execução da candidata revisada — 1 linha(s). Prévia: [[14795490]].

Conferência — A pergunta final preserva a intenção da original e esclarece a unidade como internações do SUS. A consulta conta linhas de `internacao`, cuja granularidade é uma AIH/internação, sem joins que possam duplicar registros, e `MARCA_UTI > 0` é o indicador apropriado de utilização de UTI (não o valor faturado em `VAL_UTI`). Não há filtros temporais ou outros recortes não solicitados. O resultado informado, 14.795.490, corresponde à contagem indicada pelo esquema.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT008 · Invalid

Quantos casos de VDRL positivo foram registrados?

Redação examinada — Em quantas internações há registro de exame VDRL?

A coluna IND_VDRL registra se o exame foi realizado, não se o resultado foi positivo. A pergunta candidata mudou a intenção original e a consulta conta exames registrados; o banco não permite responder quantos casos tiveram VDRL positivo. Excluir.

Expectativa na nota original — ~2.45M records
Execução da candidata revisada — 1 linha(s). Prévia: [[30637071]].

### GT009 · Corrected · amostra

Quantas especialidades médicas estão cadastradas?

Redação examinada — Quantas especialidades constam no cadastro de especialidades do CNES disponível na base?

O cadastro e o código da especialidade do leito da AIH são domínios diferentes.

Expectativa na nota original — 33 specialties
Execução da candidata revisada — 1 linha(s). Prévia: [[70]].

Conferência — O cadastro e o código da especialidade do leito da AIH são domínios diferentes. Conferidos o SQL e o resultado para a redação final.

### GT010 · Corrected

Quantos casos obstétricos foram registrados?

Redação examinada — Quantas internações em leitos obstétricos foram registradas?

ESPEC = 2 identifica leito obstétrico, conforme o catálogo. A consulta candidata está correta: conta as linhas de internacao, cada uma correspondente a uma AIH. A redação foi especificada para distinguir esse critério de outras interpretações, como internações com diagnóstico do capítulo O da CID.

Expectativa na nota original — ~2.89M records
Execução da candidata revisada — 1 linha(s). Prévia: [[37822440]].

Conferência — A reformulação esclarece razoavelmente “casos obstétricos” como internações em leitos obstétricos, e o SQL corresponde a esse escopo: ESPEC = 2 identifica a especialidade obstétrica no domínio de internacao, e COUNT(*) conta internações, unidade de análise de cada linha do fato. O esquema reporta 37.822.440 internações com ESPEC = 2. Não há junções que dupliquem linhas nem filtros temporais ou outros filtros não solicitados.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT011 · Unverifiable

Quantos pacientes têm vínculo previdenciário informado?

A tabela registra uma linha por AIH e não fornece identificador de paciente para contar pessoas distintas. A candidata muda a unidade solicitada: conta internações com VINCPREV não nulo e diferente de zero (22.168), não pacientes. Portanto, não é possível verificar a resposta à pergunta original com este banco.

Expectativa na nota original — ~7,473 records with non-zero VINCPREV
Execução da candidata revisada — 1 linha(s). Prévia: [[22168]].

### GT012 · Invalid

Quantos pacientes têm nível de instrução informado?

A base não permite contar pacientes distintos: cada linha representa uma AIH e o catálogo não informa um identificador de paciente. A consulta conta internações (AIHs) com INSTRU diferente de zero, não pacientes; portanto, não mede o construto solicitado.

Expectativa na nota original — ~103,725 records with non-zero INSTRU
Execução da candidata revisada — 1 linha(s). Prévia: [[2496992]].

### GT013 · Invalid

Quantos pacientes do sexo masculino foram internados?

A tabela tem uma linha por AIH, não por paciente, e não há identificador de paciente para deduplicar internações. A consulta conta AIHs masculinas, não pacientes únicos; portanto, não mede o construto solicitado.

### GT014 · Corrected · amostra

Quantas internações por meningite ocasionaram em morte?

Redação examinada — Quantas internações terminaram em óbito entre aquelas com diagnóstico principal de meningite das categorias CID-10 G00 a G03?

A busca de palavras em descrições pode incluir negações e perder etiologias. O grupo operacional foi delimitado por categorias.

Conferência — A busca de palavras em descrições pode incluir negações e perder etiologias. O grupo operacional foi delimitado por categorias. Conferidos o SQL e o resultado para a redação final.

### GT015 · Valid · amostra

Qual a descrição do código CID A15?

A consulta corresponde à intenção de buscar a descrição do código A15 na dimensão `cid`. A execução retorna a descrição registrada, sem problemas de junção, filtro ou granularidade.

Expectativa na nota original — 'Tuberc respirat c/conf bacteriol e histolog'
Execução da candidata revisada — 1 linha(s). Prévia: [['Tuberc respirat c/conf bacteriol e histolog']].

Conferência — A pergunta pede a descrição do código CID A15. A consulta filtra exatamente cid.CID = 'A15' e retorna DESCRICAO da dimensão cid, compatível com o esquema e com a codificação CID sem ponto. É uma consulta cadastral, não envolve contagem, períodos nem joins; o resultado contém uma linha.

### GT017 · Corrected · amostra

Qual o tempo médio de permanência hospitalar?

Redação examinada — Qual o tempo médio de permanência hospitalar, em dias, entre as internações do SUS registradas na base?

A consulta candidata usa a tabela inexistente `internacao` sem delimitar a tabela, mas o fato correto é `internacao`; ajustei a referência para o nome usado no catálogo. `DIAS_PERM` mede permanência em dias, e a média considera uma linha por AIH. O resultado informado, cerca de 4,92 dias, é compatível com o catálogo; o valor aproximado de 5,35 nas notas originais não é sustentado pela execução apresentada. A pergunta explicita a população SUS registrada na base.

Expectativa na nota original — ~5.35 days
Execução da candidata revisada — 1 linha(s). Prévia: [[4.919910032123528]].

Conferência — A pergunta final preserva o sentido da original e esclarece de forma razoável o escopo: média de permanência, em dias, das internações registradas na base. O SQL usa a tabela correta (`internacao`) e calcula `AVG(DIAS_PERM)` sobre as AIHs, que são a unidade de análise disponível; não afirma contar pessoas únicas. Não há joins que possam duplicar linhas, filtros ou denominadores adicionais, nem recorte temporal não solicitado. O resultado é compatível com a média descrita no esquema (cerca de 4,92 dias).

### GT018 · Corrected

Quantos habitantes tem o município que tem a maior população segundo dados do IBGE?

Redação examinada — Segundo os dados socioeconômicos disponíveis, qual município tinha a maior população no ano mais recente disponível (2024) e quantos habitantes tinha?

A candidata fixou 2024, que é o ano mais recente disponível em socioeconomico, mas a consulta retornava apenas o valor máximo, sem identificar o município pedido na intenção original. A versão corrigida retorna o município e sua população; se houver empate no máximo, preserva todos os municípios empatados.

Expectativa na nota original — São Paulo
Execução da candidata revisada — 1 linha(s). Prévia: [['São Paulo', 11895578]].

Conferência — A pergunta final esclarece razoavelmente a ambiguidade temporal da original ao pedir o ano mais recente disponível, 2024. O SQL usa corretamente socioeconomico.NU_ANO = 2024, seleciona a maior QT_POPULACAO e relaciona o código municipal a municipios.CO_MUNICIPIO_6D para obter o nome. A tabela socioeconomico contém dados de 2024, e a consulta não introduz filtros nem joins que alterem a população comparada. O resultado identifica São Paulo com 11.895.578 habitantes.

### GT019 · Corrected · amostra

Quais os cinco municípios com mais internações obstétricas registradas?

Redação examinada — Quais são os cinco municípios de residência dos pacientes com mais internações classificadas como leito obstétrico?

A consulta candidata usa MUNIC_RES, portanto ordena municípios pela residência do paciente, não pela localização do hospital. A pergunta foi esclarecida para explicitar essa convenção e que a classificação obstétrica se refere a ESPEC = 2. O mapeamento dos códigos 5300xx do DF para Brasília evita perder essas internações na junção; o SQL candidato atende ao construto.

Expectativa na nota original — São Luís, Porto Alegre, Imperatriz, Pelotas, Canoas
Execução da candidata revisada — 5 linha(s). Prévia: [['SP', 'São Paulo', 1854412], ['RJ', 'Rio de Janeiro', 932469], ['DF', 'Brasília', 617964]].

Conferência — A pergunta esclarecida especifica municípios de residência, então usar MUNIC_RES é adequado; o tratamento dos códigos 5300xx do DF evita perder essas internações no vínculo com municípios. ESPEC = 2 corresponde a leito obstétrico no domínio da AIH, e COUNT(*) conta internações, a unidade solicitada, não pessoas únicas. O ranking não impõe filtros ou denominadores adicionais.

### GT021 · Invalid

Quais são os 5 procedimentos mais realizados?

Redação examinada — Quais são os 5 procedimentos que constam no maior número de internações (AIHs)?

A candidata conta AIHs distintas por procedimento, o que evita contar como procedimentos adicionais as linhas repetidas do mesmo código em internações longas. A pergunta foi esclarecida para explicitar essa unidade de contagem. A junção apenas com `procedimentos` deixa de fora códigos documentados somente em `procedimentos_manuais`; a dimensão combinada inclui esses códigos.

Expectativa na nota original — PARTO NORMAL ~3.2M
Execução da candidata revisada — 5 linha(s). Prévia: [['PARTO NORMAL', 17714531], ['TRATAMENTO DE PNEUMONIAS OU INFLUENZA (GRIPE)', 11962505], ['PARTO CESARIANO', 11426853]].

Conferência — A pergunta esclarecida mantém a intenção original e define adequadamente a unidade como AIHs: COUNT(DISTINCT ip.N_AIH) conta internações que registraram cada procedimento, sem inflar por linhas repetidas. Porém, o SQL agrupa apenas por NOME_PROC, não por PROC_REA. No SIHRD9, descrições podem corresponder a códigos distintos; agrupá-las funde procedimentos e pode alterar o ranking dos cinco primeiros. Assim, a consulta não garante os cinco procedimentos mais frequentes por código.

### GT022 · Corrected · amostra

Quantos hospitais registraram pelo menos uma morte?

A consulta conta CNES distintos entre as internações com MORTE = true, correspondendo à intenção. O SQL usa a tabela e o campo corretos no catálogo. O resultado observado é 6.019; a nota de 610 hospitais está inconsistente e não justifica alterar a consulta.

Expectativa na nota original — 610 hospitals
Execução da candidata revisada — 1 linha(s). Prévia: [[6019]].

Conferência — A pergunta e o SQL são semanticamente consistentes para contar hospitais distintos (CNES) com ao menos uma internação em que MORTE = true. O COUNT(DISTINCT CNES) evita contar repetidamente hospitais com múltiplos óbitos, e não há joins que possam duplicar linhas. O resultado, 6.019, é contagem cadastral no escopo da base SIH-RD de internações encerradas entre 2008 e 2025, não de pessoas ou de hospitais com causa de óbito específica; MORTE é o indicador de óbito durante a internação. Não se pediu recorte temporal ou geográfico adicional.

### GT023 · Corrected

Quantas internações de UTI resultaram em óbito?

O SQL usa MARCA_UTI > 0, que identifica internações com utilização de UTI, e MORTE = true, que identifica óbito durante a internação. VAL_UTI representa valor faturado de UTI, não o indicador canônico de utilização; por isso, a contagem candidata pode diferir da consulta original.

Expectativa na nota original — 266,356
Execução da candidata revisada — 1 linha(s). Prévia: [[3298368]].

Conferência — A pergunta e o SQL são semanticamente consistentes: a unidade contada é a internação/AIH, e `MARCA_UTI > 0` identifica uso de UTI, enquanto `MORTE = true` indica óbito durante a internação. A tabela `internacao` tem uma linha por AIH, portanto `COUNT(*)` não duplica internações. Não há joins, denominador, recorte temporal ou filtros adicionais que alterem o escopo pedido. O resultado reporta 3.298.368 internações com uso de UTI que terminaram em óbito; não afirma identificar pessoas únicas nem a causa do óbito.

### GT024 · Corrected

Quais hospitais têm mais de 1000 internações registradas?

A candidata mudou a intenção original: pergunta quantos hospitais atendem ao critério, em vez de listar quais são. O SQL foi ajustado para usar a tabela correta `internacao` e listar os CNES dos hospitais com mais de 1000 AIHs.

Conferência — A consulta corresponde à pergunta: conta internações (AIHs encerradas, não pessoas únicas) por hospital executante, usando a junção válida e completa internacao.CNES = hospital.CNES, e retorna apenas hospitais com mais de 1.000 internações. Como N_AIH é único por internação e a dimensão hospital tem uma linha por CNES, os joins não duplicam contagens. A pergunta não especifica período, então o escopo é toda a cobertura disponível da base, 2008–2025; não há filtro de período ou outra restrição não solicitada. CNES identifica os hospitais, sem que seja necessário acrescentar nomes.

### GT025 · Invalid

Quantas internações com VDRL positivo resultaram em morte?

IND_VDRL registra se o exame VDRL foi informado, não se o resultado foi positivo. Portanto, o banco não permite contar internações com VDRL positivo; a redação candidata altera o construto para exame registrado e não atende à intenção original.

Expectativa na nota original — 822
Execução da candidata revisada — 1 linha(s). Prévia: [[12794]].

### GT026 · Corrected · amostra

Qual o valor médio das internações que resultaram em óbito?

O SQL calcula a média de VAL_TOT nas AIHs com MORTE = true, que representa óbito durante a internação. A tabela internacao tem uma linha por AIH, e excluir VAL_TOT nulo é compatível com o cálculo da média.

Expectativa na nota original — ~R$ 9,361.93
Execução da candidata revisada — 1 linha(s). Prévia: [[5360.0469770629425]].

Conferência — A consulta calcula a média de VAL_TOT por internação com MORTE = true, correspondendo à pergunta sobre o valor médio das internações que resultaram em óbito. A unidade é a AIH/internação, não pessoas únicas; não há joins que dupliquem linhas nem filtros adicionais que restrinjam o escopo. O resultado abrange as internações disponíveis de 2008 a 2025; 2025 está incompleto, e VAL_TOT é nominal, sem correção inflacionária.

### GT027 · Corrected · amostra

Quantas internações obstétricas foram registradas em UTI?

Redação examinada — Quantas internações obstétricas utilizaram UTI?

A consulta candidata usa corretamente ESPEC = 2 para leito obstétrico e MARCA_UTI > 0 para indicar utilização de UTI. Ajustei a redação para explicitar esse construto: VAL_UTI representa valor faturado, não a utilização da UTI.

Expectativa na nota original — 4,489
Execução da candidata revisada — 1 linha(s). Prévia: [[168889]].

Conferência — A pergunta final preserva o sentido da original: conta internações obstétricas que utilizaram UTI. ESPEC = 2 corresponde a leito obstétrico no domínio da AIH, e MARCA_UTI > 0 é o indicador apropriado de uso de UTI, não o valor faturado. A tabela tem uma linha por AIH/internação, portanto COUNT(*) não duplica pessoas ou internações por joins; nenhum join é usado. O SQL não acrescenta filtros temporais nem outros filtros não pedidos. O resultado é 168.889 internações — não pessoas únicas.

### GT028 · Unverifiable

Quais sao os 10 municípios com mais de 100 internações com a maior taxa de mortalidade?

Redação examinada — Considerando as internações do SIH-RD com alta entre 2008 e 2025, quais são os 10 municípios de residência com mais de 100 internações e as maiores taxas de óbito durante a internação? Apresente também o total de internações e de óbitos por município.

A intenção original mede óbitos durante a internação por município de residência, não por município do hospital. A candidata altera a classificação ao converter códigos de regiões administrativas do DF em Brasília; o ajuste usa a junção direta indicada pelo catálogo e preserva os códigos sem correspondência, sem atribuí-los arbitrariamente a outro município. A redação explicita residência, o desfecho, o período disponível e pede os totais que ajudam a interpretar a taxa.

### GT029 · Corrected

Qual é o valor médio de UTI para homens?

Redação examinada — Qual é o valor médio faturado de UTI entre as internações de homens com valor de UTI positivo?

O SQL candidato corresponde à intenção registrada: calcula a média de VAL_UTI para internações masculinas e considera apenas valores positivos. A redação foi esclarecida para explicitar esse recorte; valor positivo faturado não é necessariamente equivalente a todo uso de UTI indicado por MARCA_UTI. O resultado executado diverge da estimativa nas notas, mas isso, por si só, não justifica alterar a consulta.

Expectativa na nota original — ~R$ 8,386.01
Execução da candidata revisada — 1 linha(s). Prévia: [[4356.359335927652]].

Conferência — A pergunta final esclarece uma interpretação razoável da original: média do valor de UTI faturado apenas nas internações masculinas com VAL_UTI positivo. O SQL calcula exatamente essa média. SEXO = 1 corresponde a homens; VAL_UTI > 0 seleciona faturamento positivo, sem confundi-lo com uso de UTI indicado por MARCA_UTI.

### GT030 · Corrected

Quantas mulheres foram internadas?

Redação examinada — Quantas internações de pacientes do sexo feminino foram registradas?

Contar AIHs femininas; não há identificador para deduplicar mulheres.

Conferência — A pergunta final preserva o sentido da original ao interpretar “quantas mulheres foram internadas” como contagem de internações de pacientes do sexo feminino; o SQL conta linhas da tabela internacao, cuja unidade é uma AIH/internação, não pessoas únicas. SEXO IN (2,3) é um filtro seguro para feminino: no fato só ocorre o código 3, e o 2 não altera o resultado. Não há joins, duplicação, denominador ou recorte temporal não solicitado. A resposta deve ser entendida como contagem de internações na cobertura da base, não de mulheres únicas.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT031 · Valid · amostra

Qual a latitude e longitude de Porto Alegre?

A consulta busca as coordenadas do município pelo nome na dimensão `municipios`. A correspondência retornada é única, e o SQL candidato corresponde à intenção original.

Conferência — A consulta corresponde à pergunta: retorna latitude e longitude da linha de Porto Alegre na dimensão `municipios`. O filtro usa o nome exato, com acentuação compatível, e retorna uma linha. Não há junções, alteração de denominador, recorte temporal nem perda de cobertura relevante; a pergunta pede as coordenadas cadastrais do município.

### GT032 · Valid · amostra

Quantos municípios estão no estado do RS?

A consulta conta as linhas da dimensão municipios filtradas pela sigla do Rio Grande do Sul. O catálogo confirma que a dimensão contém municípios brasileiros e que SG_UF armazena a sigla da UF; a execução retorna 497.

Conferência — A pergunta pede a contagem cadastral de municípios no Rio Grande do Sul. A consulta conta linhas da dimensão `municipios` filtradas por `SG_UF = 'RS'`, unidade e escopo compatíveis com o pedido; não há joins, filtros adicionais nem problema de cobertura indicado para essa contagem. O resultado informado é 497.

### GT033 · Corrected · amostra

Qual a idade média dos pacientes internados?

Redação examinada — Qual a idade média, em anos, dos pacientes nas internações registradas?

A coluna IDADE já está em anos completos, e a média da consulta corresponde à média por AIH (internação), não à média de pacientes únicos. A redação foi ajustada para explicitar essa granularidade.

Conferência — A pergunta esclarece que a média é sobre as internações registradas, então calcular AVG(IDADE) por linha corresponde à unidade de análise da tabela (uma linha por AIH), não a pessoas únicas. IDADE já está normalizada em anos, e o filtro de nulos não altera o sentido da métrica.

### GT034 · Corrected · amostra

Quantas internações duraram mais de 30 dias?

DIAS_PERM representa os dias de permanência por AIH, e o filtro > 30 corresponde à intenção original. A nota de resultado esperado (~313.285) diverge da execução, mas não altera a correção semântica da consulta.

Expectativa na nota original — ~313,285
Execução da candidata revisada — 1 linha(s). Prévia: [[3235236]].

Conferência — A pergunta e o SQL são semanticamente equivalentes: a unidade de análise de `internacao` é uma AIH encerrada, portanto uma internação, e `DIAS_PERM > 30` seleciona as que tiveram permanência superior a 30 dias. `COUNT(*)` conta cada AIH uma vez; não há joins que possam duplicar linhas nem filtros adicionais que reduzam a cobertura. O resultado informado é 3.235.236 internações.

### GT035 · Corrected · amostra

Qual o diagnóstico mais comum nas internações?

Redação examinada — Qual é o diagnóstico principal mais comum entre as internações hospitalares do SUS? Em caso de empate, liste todos os diagnósticos empatados.

A pergunta original não especifica o tipo de diagnóstico; explicitei diagnóstico principal, que é o campo disponível e usado pela candidata. A contagem é por internação/AIH e por código, para não fundir códigos diferentes com a mesma descrição. O LEFT JOIN preserva códigos ausentes de cid, e cid_manuais fornece as descrições desses códigos. A candidata também usava LIMIT 1, que poderia omitir diagnósticos empatados.

Expectativa na nota original — 'Parto espontaneo cefalico' ~984,336
Execução da candidata revisada — 1 linha(s). Prévia: [['O800', 'Parto espontaneo cefalico', 13546739]].

Conferência — A pergunta esclarecida preserva a intenção original e especifica que se trata de DIAG_PRINC, a variável adequada para diagnóstico; não confunde diagnóstico principal com causa do óbito. O SQL conta linhas de internacao, cuja unidade é uma AIH/internação, e portanto responde qual diagnóstico principal aparece mais em internações, não quantas pessoas únicas o tiveram. Os LEFT JOINs preservam a cobertura, inclusive códigos complementados em cid_manuais, sem multiplicação relevante: cada tabela é uma dimensão de códigos CID. O agrupamento por código evita fundir diagnósticos distintos com descrições iguais, e RANK() = 1 retorna todos os códigos empatados no máximo. Não há filtros temporais ou outros filtros não pedidos; a pergunta abrange a cobertura da base SIHRD9 (altas de 2008 a 2025), e o código de diagnóstico principal tem cobertura na base. O resultado informado mostra O800 como único máximo, com 13.546.739 internações.

### GT036 · Corrected · amostra

Quantas internações ocorreram em 2015?

Redação examinada — Quantas internações tiveram entrada em 2015?

A consulta candidata conta internações pela data de alta (DT_SAIDA), mas a intenção original usa a data de entrada (DT_INTER). A pergunta foi especificada como entrada em 2015 para preservar essa intenção e evitar ambiguidade.

Conferência — A pergunta final esclarece que o recorte é pela data de entrada. `year(DT_INTER) = 2015` corresponde a esse critério, e `COUNT(*)` conta internações porque cada linha de `internacao` representa uma AIH única.

### GT037 · Invalid

Quantos pacientes nasceram antes de 1950?

A tabela registra uma linha por AIH, não por paciente, e o catálogo não identifica uma chave única de paciente. A consulta conta internações de pessoas com data de nascimento anterior a 1950; não permite contar pacientes únicos. Não há ajuste verificável que responda à intenção original.

### GT038 · Unverifiable

Qual município teve o maior número de internações masculinas em 2020?

Redação examinada — Entre os municípios identificáveis na dimensão de municípios, qual teve o maior número de internações de pacientes do sexo masculino iniciadas em 2020, considerando o município de residência do paciente?

A consulta candidata usa DT_SAIDA, mas a consulta original define o período pela data de internação (DT_INTER); a pergunta foi esclarecida para explicitar essa convenção e o município de residência, conforme MUNIC_RES na intenção original. O JOIN interno deixa de fora códigos de residência que não têm correspondência na dimensão, incluindo regiões administrativas do DF; o texto limita, portanto, a comparação aos municípios identificáveis nessa dimensão.

### GT039 · Ambiguous

Quais são as três causas de morte mais frequentes entre mulheres?

Redação examinada — Quais são as três causas de óbito registradas mais frequentes entre as internações de mulheres com causa de óbito informada?

Usada a causa registrada no CID_MORTE, cuja cobertura é parcial.

Conferência — A reformulação e o SQL são semanticamente alinhados para contar internações de mulheres com óbito e CID_MORTE informado: SEXO IN (2,3) representa feminino no fato, e os joins às tabelas CID não devem duplicar registros. Porém, CID_MORTE só tem cobertura real de 2008 a 2014; excluir os placeholders elimina os anos seguintes sem explicitar essa perda. Assim, os resultados são apenas do período histórico com causa codificada, não um ranking geral de causas de óbito entre mulheres. Além disso, a unidade contada é internação, não pessoa única.

### GT040 · Unverifiable

Qual a taxa de mortalidade infantil média no Brasil?

Redação examinada — Qual foi a taxa média de mortalidade infantil registrada nos indicadores socioeconômicos municipais disponíveis no Brasil, considerando todos os anos disponíveis?

A candidata mudou o construto: calcula uma razão nacional agregada para 2021, enquanto a intenção original é a média do indicador VL_MORT_INFANTIL disponível em socioeconomico. A redação explicita que se trata da média dos registros municipais e dos anos disponíveis, não de uma taxa nacional ponderada por nascidos vivos. A consulta usa somente valores não nulos.

Expectativa na nota original — ~19.23
Execução da candidata revisada — 1 linha(s). Prévia: [[13.429597867079291]].

### GT041 · Corrected

Quantos hospitais atenderam casos de UTI em 2020?

Redação examinada — Quantos estabelecimentos hospitalares distintos atenderam internações com uso de UTI e entrada em 2020?

Uso de UTI é identificado pela marca, independentemente da cobrança.

Expectativa na nota original — 129 hospitals in 2020
Execução da candidata revisada — 1 linha(s). Prévia: [[1372]].

Conferência — A pergunta final explicita uma interpretação razoável da pergunta original: contar CNES distintos de hospitais com internações que usaram UTI (MARCA_UTI > 0) e cuja entrada ocorreu em 2020. O SQL aplica exatamente esses critérios e conta estabelecimentos distintos, não internações. Usar DT_INTER é adequado porque a pergunta final especifica entrada; não há junções que possam duplicar linhas. O resultado informado é 1.372.

### GT042 · Corrected

Quantas internações de pacientes com mais de 70 anos ocorreram no inverno (junho a agosto)?

Redação examinada — Quantas internações de pacientes com mais de 70 anos ocorreram no inverno (junho a agosto)? Considere a data de internação (entrada).

A pergunta esclarece que o período sazonal é definido pela data de entrada, como na consulta original. DT_INTER e IDADE são campos adequados; IDADE está expressa em anos completos. COUNT(N_AIH) conta as internações, sem junções que alterem a granularidade.

Expectativa na nota original — ~710,298
Execução da candidata revisada — 1 linha(s). Prévia: [[7655591]].

Conferência — A SQL corresponde à pergunta: conta AIHs únicas por linha na tabela `internacao`, usa `IDADE > 70` (idade já normalizada em anos completos) e seleciona junho a agosto pela data de entrada `DT_INTER`, conforme o esclarecimento. O resultado abrange o período disponível na base; conta internações, não pessoas únicas.

### GT043 · Corrected · amostra

Quantas internações tiveram tanto diagnóstico principal quanto secundário?

Redação examinada — Quantas internações tiveram diagnóstico principal e pelo menos um diagnóstico secundário registrado?

DIAG_PRINC nunca é nulo, mas o SQL candidato verifica apenas DIAG_SECUN e DIAGSEC1, deixando de contar internações cujo diagnóstico secundário aparece em DIAGSEC2–DIAGSEC9. A consulta corrigida considera o formato antigo em DIAG_SECUN e os campos secundários usados a partir de 2015, excluindo os placeholders documentados.

Conferência — A pergunta esclarecida pede internações com ao menos um diagnóstico secundário registrado. A consulta conta linhas de `internacao` — uma por AIH/internação — e inclui tanto `DIAG_SECUN` quanto `DIAGSEC1`–`DIAGSEC9`, cobrindo as diferentes colunas usadas ao longo do tempo. Exclui corretamente os placeholders de `DIAG_SECUN` e os valores vazios/null das colunas `DIAGSEC`; `DIAG_PRINC` é sempre preenchido. Não há joins que dupliquem linhas nem filtros de período não solicitados. O resultado conta internações, não pessoas únicas.

### GT044 · Ambiguous

Qual o custo médio de UTI por faixa etária dos pacientes?

Redação examinada — Qual o custo médio de UTI por faixa etária dos pacientes (menores de 18, 18 a 59, 60 ou mais)?

A redação esclarece as faixas etárias sem alterar a intenção original. O SQL usa IDADE, registrada em anos completos, e calcula a média de VAL_UTI entre internações com valor de UTI positivo, conforme o construto de custo solicitado. A tabela internacao e a granularidade por AIH estão corretas.

Expectativa na nota original — Menor ~10625.78, Adulto ~7756.06, Idoso ~7628.91
Execução da candidata revisada — 3 linha(s). Prévia: [['Idoso', 3983.040775973246], ['Adulto', 3920.208189332716], ['Menor', 5585.117604612215]].

Conferência — As faixas etárias estão corretamente implementadas: IDADE já está em anos, e os limites correspondem a menores de 18, 18–59 e 60 ou mais. VAL_UTI é a variável adequada para valores faturados, mas o filtro VAL_UTI > 0 calcula a média apenas entre internações com valor positivo de UTI, não entre todas as internações com uso de UTI. MARCA_UTI indica uso; há internações com valor lançado sem essa marca e internações marcadas sem valor positivo. Como a pergunta não define o denominador, o SQL é válido apenas para a interpretação de média dos valores positivos faturados, não necessariamente custo médio entre pacientes que usaram UTI.

### GT046 · Ambiguous

Qual a evolução de internações para cada ano?

Redação examinada — Qual a evolução do número de internações por ano de admissão?

A intenção original é acompanhar internações por ano de entrada (DT_INTER). A candidata mudou o recorte para o ano de alta (DT_SAIDA) e ordenou os anos pela contagem, o que não mostra a evolução cronológica. A pergunta final explicita o critério temporal.

Conferência — A consulta conta corretamente internações (uma linha por AIH) por ano de admissão, conforme a pergunta esclarecida; não conta pessoas únicas. Porém, inclui 2025, cujo período final está incompleto na base, sem sinalizar isso. Como a pergunta pede uma evolução anual, o total de 2025 não é comparável a anos completos e pode distorcer a tendência.

### GT047 · Corrected · amostra

Quantas internações por doença respiratória ocorrem no inverno (junho a agosto)?

Redação examinada — Quantas internações por doença respiratória ocorrem no inverno (junho a agosto)? Considere a data de internação (entrada).

A redação original não especificava se o período sazonal deveria ser definido pela entrada ou pela alta. A pergunta final explicita a data de entrada, conforme a intenção indicada pelo SQL original. O SQL candidato conta AIHs cujo diagnóstico principal começa com J e cuja data de internação cai entre junho e agosto; não identifiquei necessidade de substituí-lo.

Conferência — A consulta corresponde à pergunta esclarecida: conta linhas de `internacao` — cuja unidade é uma AIH/internação — com diagnóstico principal no capítulo respiratório CID-10 J e mês da data de entrada (`DT_INTER`) em junho, julho ou agosto. Não há junções que multipliquem registros nem filtros adicionais não solicitados; o total abrange os anos disponíveis na base.

### GT048 · Ambiguous

Quais são as 10 principais causas de morte (com descrição)?

Redação examinada — Quais são as dez causas de óbito registradas mais frequentes, com descrição, entre as internações com causa informada?

Limitado aos óbitos com causa registrada.

Conferência — A consulta usa a variável clínica correta (CID_MORTE), filtra internações com óbito e causa preenchida, e conta internações por código sem multiplicação nos joins. Porém, CID_MORTE só contém causas reais de 2008 a 2014; sem explicitar esse recorte, o resultado parece representar todo o período do SIHRD9, embora cubra apenas a parcela histórica com causa registrada. A pergunta final restringe a internações com causa informada, mas não deixa claro esse limite temporal.

### GT049 · Corrected · amostra

Qual a taxa de mortalidade no estado do Rio Grande do Sul em 2021?

Redação examinada — Qual foi a taxa de mortalidade das internações de pacientes residentes no Rio Grande do Sul, com entrada no hospital em 2021?

A consulta candidata usa DT_SAIDA, mas a intenção original seleciona internações pela data de entrada (DT_INTER); o SQL foi ajustado para preservar esse recorte. «No estado» também não distingue residência de local do atendimento: a consulta original usa MUNIC_RES, então a pergunta explicita residência do paciente. A taxa é calculada sobre AIHs, a granularidade da tabela.

Expectativa na nota original — ~7.84%
Execução da candidata revisada — 1 linha(s). Prévia: [[7.84]].

Conferência — A pergunta final esclarece uma interpretação razoável da original: residência no RS e ano pela data de entrada. O SQL aplica esses filtros e usa MORTE, que indica óbito durante a internação, com a proporção de óbitos sobre todas as internações elegíveis como denominador. A unidade é internação, não pessoa única; a junção com municipios não causa perda relevante para o RS.

### GT050 · Corrected · amostra

Qual a taxa de mortalidade para faixa etária 30-45?

Redação examinada — Qual percentual das internações SUS de pacientes com idade registrada de 30 a 45 anos, inclusive, terminou em óbito durante a internação?

A consulta calcula corretamente a proporção de AIHs com MORTE = true entre as internações cuja IDADE está entre 30 e 45, inclusive. A redação foi esclarecida para explicitar o denominador e que o óbito é durante a internação. A nota original de aproximadamente 1,64% não substitui a semântica da consulta; a execução candidata retorna 1,75%.

Expectativa na nota original — ~1.64%
Execução da candidata revisada — 1 linha(s). Prévia: [[1.75]].

Conferência — A pergunta esclarece que pede o percentual de internações, não de pessoas únicas, e o SQL calcula óbitos durante a internação sobre todas as internações com IDADE entre 30 e 45 anos, inclusive. IDADE está normalizada em anos no SIHRD9; MORTE é o indicador de óbito na internação. A consulta usa a tabela e os identificadores válidos, sem joins que dupliquem linhas nem filtros não solicitados. O resultado abrange a cobertura disponível da base (2008–2025); 2025 está incompleto.

### GT051 · Corrected · amostra

Quais são os 10 municípios com mais internações?

Redação examinada — Quais são os 10 municípios de residência dos pacientes com mais internações? Considere as regiões administrativas do Distrito Federal como Brasília.

A intenção é contar internações por município de residência, e cada linha de internacao corresponde a uma AIH. A consulta candidata agrega códigos no intervalo 530000–539999 como Brasília, embora o catálogo identifique como regiões administrativas do DF apenas códigos 5300xx; o intervalo mais amplo pode associar códigos indevidos a Brasília. A pergunta esclarece a convenção adotada para o DF.

Conferência — A pergunta final esclarece razoavelmente “municípios” como municípios de residência, sem trocar a métrica clínica: COUNT(*) conta internações (linhas da tabela), não pessoas únicas. O SQL usa MUNIC_RES, agrega por município e UF, e consolida os códigos 5300xx do DF em Brasília, conforme solicitado. O JOIN com municipios mantém os demais códigos de residência válidos; os identificadores usados existem no schema. A consulta cobre todo o período disponível na base, inclusive 2025 incompleto, então os totais são os registros presentes nesse arquivo, não uma série anual completa.

### GT052 · Corrected

Quantos códigos CID-10 distintos existem?

Redação examinada — Quantos códigos CID-10 distintos existem na tabela cid?

A redação candidata, “estão disponíveis”, pode ampliar o escopo para incluir códigos de cid_manuais, diferentemente da intenção original, que consulta cid. Além disso, COUNT(*) conta linhas, não códigos distintos. A consulta corrigida preserva o escopo e a contagem distintos pedidos.

Expectativa na nota original — 14,262 distinct codes
Execução da candidata revisada — 1 linha(s). Prévia: [[14253]].

Conferência — A pergunta final restringe explicitamente a contagem aos códigos da tabela `cid`, e o SQL faz exatamente `COUNT(DISTINCT CID)` nessa tabela. A dimensão `cid` contém 14.253 linhas e a consulta retorna 14.253 códigos distintos. O escopo é cadastral, não uma contagem de códigos observados nas internações; portanto, códigos complementares em `cid_manuais` não precisam ser incluídos.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT053 · Corrected

Qual o valor total gasto em internações?

Soma monetária reexecutada em centavos (DECIMAL).

Conferência — A consulta soma VAL_TOT, o valor total nominal faturado por AIH, em todas as internações do SIHRD9; N_AIH é único por linha, portanto não há duplicação da unidade de análise. O escopo é a base disponível (2008–2025, com 2025 incompleto), e o arredondamento para reais inteiros é compatível com a pergunta.

### GT054 · Corrected · amostra

Qual o maior valor de internação registrado?

Redação examinada — Qual foi o maior valor total nominal de uma AIH de internação registrado?

O SQL candidato usa a tabela correta e calcula o máximo de VAL_TOT, mas o texto pode ser mais preciso: VAL_TOT é o valor total nominal da AIH, não um valor ajustado ou uma medida genérica de custo. A tabela internacao tem uma linha por AIH; removi aspas desnecessárias e acrescentei essa precisão sem alterar o construto.

Conferência — A pergunta esclarece razoavelmente “valor de internação” como o valor total nominal de uma AIH. `internacao` tem uma linha por AIH e `MAX(VAL_TOT)` retorna o maior valor total registrado, sem duplicação de joins nem filtro temporal ou de cobertura não solicitado. O resultado é nominal, conforme a pergunta, e a consulta não confunde faturamento de UTI com uso de UTI.

### GT055 · Corrected · amostra

Quantas internações possuem raça/cor identificada, excluindo sem informação?

A consulta conta linhas de internacao, cuja granularidade é uma AIH, e inclui apenas os códigos 1 a 5 de RACA_COR. O código 99, que significa sem informação e não consta na dimensão de raça/cor, fica corretamente excluído.

Conferência — A consulta é semanticamente equivalente à pergunta: cada linha de `internacao` representa uma internação, e `RACA_COR IN (1, 2, 3, 4, 5)` conta as internações com raça/cor identificada, excluindo o código 99 («Sem informação»). Os códigos são numéricos, não há joins que dupliquem linhas e o escopo abrange toda a base.

### GT056 · Unverifiable

Quantas internações ocorreram em 2020?

Redação examinada — Quantas internações com alta em 2020 ocorreram?

A consulta candidata filtra pela data de entrada, mas a base usa DT_SAIDA como data de competência para recortes temporais. A pergunta foi especificada como internações com alta em 2020 para explicitar essa convenção; cada linha de internacao representa uma AIH encerrada.

### GT057 · Corrected · amostra

Qual a menor idade registrada nas internações?

A pergunta corresponde à menor idade em anos completos registrada no campo IDADE. O SQL calcula o mínimo sobre todas as internações, sem filtros ou junções que alterem a população; idade zero é um valor válido para menores de um ano.

Conferência — A pergunta pede a menor idade registrada entre as internações, e `MIN(IDADE)` sobre `internacao` corresponde diretamente à unidade de análise (uma linha por internação), sem joins que dupliquem linhas, filtros ou restrições temporais não solicitados. No SIHRD9, `IDADE` está normalizada em anos completos; portanto, o resultado 0 significa idade registrada como menos de um ano, não necessariamente idade exata de zero anos.

### GT058 · Corrected · amostra

Qual o total de dias de internação registrados?

A intenção e a redação candidata coincidem. A soma de DIAS_PERM sobre internacao calcula o total de dias de permanência registrados; não há necessidade de alterar a consulta candidata.

Expectativa na nota original — ~99,105,732 days
Execução da candidata revisada — 1 linha(s). Prévia: [[1042157458]].

Conferência — A pergunta pede o total de dias de internação registrados, e `SUM(DIAS_PERM)` na tabela `internacao` soma os dias de permanência de cada AIH, correspondendo diretamente à unidade solicitada. A granularidade é uma internação por linha e não há joins que possam duplicar registros. O resultado abrange a cobertura da base (internações com alta entre 2008 e 2025); não há filtro temporal ou restrição clínica não pedida.

### GT059 · Corrected

Qual a maior idade registrada nas internações?

A consulta usa a tabela correta e calcula o máximo de IDADE, registrada em anos completos. O resultado observado é 129 anos; os registros de 100 anos ou mais são compatíveis com essa medida.

Conferência — A pergunta pede a maior idade registrada nas internações; `MAX(IDADE)` em `internacao` corresponde diretamente a esse escopo. Neste arquivo, `IDADE` já está normalizada em anos, e o resultado 129 é a maior idade registrada. A unidade é a internação, não pessoas únicas, conforme a pergunta.

### GT060 · Corrected

Qual a média de valor gasto por internação?

Redação examinada — Qual foi o valor médio nominal total das AIHs por internação no período coberto pela base?

A média de VAL_TOT por linha corresponde ao valor total médio por AIH, e cada linha da tabela internacao representa uma internação. O SQL candidato está correto. O valor executado (~R$ 1.601,58) difere da estimativa nas notas originais (~R$ 2.860,14); essa estimativa não justifica alterar a consulta. Os valores são nominais, não deflacionados.

Expectativa na nota original — ~R$ 2,860.14
Execução da candidata revisada — 1 linha(s). Prévia: [[1601.5774033675011]].

Conferência — A pergunta final mantém o escopo da original: média do valor gasto por internação. `AVG(VAL_TOT)` calcula o valor total nominal médio por linha de `internacao`, cuja granularidade é uma AIH/internação, sem joins que possam duplicar registros e sem filtros adicionais. A base contém o período de 2008 a 2025; qualificar o valor como nominal e explicitar esse período é compatível com a consulta, que inclui todas as linhas disponíveis. O resultado é aproximadamente R$ 1.601,58 por internação.

### GT061 · Corrected

Qual a distribuição por idade nas internações?

A consulta agrupa as internações pela idade em anos completos e conta cada AIH uma vez, sem limitar a distribuição. Isso corresponde à intenção original; a tabela `internacao` é a tabela correta no esquema atual.

Expectativa na nota original — age 0 with ~861k records
Execução da candidata revisada — 130 linha(s). Prévia: [[0, 8934410], [1, 5373762], [22, 3907925]].

Conferência — A consulta corresponde à pergunta: agrupa as internações (uma linha por AIH) pela coluna IDADE e conta cada grupo, sem filtros que restrinjam o escopo. No SIHRD9, IDADE já está normalizada em anos completos; portanto, a distribuição por essa coluna é adequada, inclusive para IDADE = 0. O resultado contém 130 grupos etários, e a ordenação decrescente apenas os apresenta do mais frequente ao menos frequente.

### GT062 · Invalid

Qual a média de valor de serviço hospitalar por paciente?

A tabela registra uma linha por AIH, mas não fornece identificador de paciente para agrupar internações da mesma pessoa. A consulta candidata calcula a média de VAL_SH por AIH, não por paciente; portanto, não mede o construto solicitado.

Expectativa na nota original — ~R$ 1,912.34
Execução da candidata revisada — 1 linha(s). Prévia: [[1041.9408788754024]].

### GT063 · Corrected · amostra

Qual a média de dias internados por idade?

A consulta agrupa pela IDADE, registrada em anos completos, e calcula a média de DIAS_PERM por grupo. Não há junções que alterem a contagem, e a redação corresponde à intenção original.

Conferência — A consulta corresponde à pergunta: agrupa as internações pela idade em anos completos (IDADE já está normalizada em anos neste arquivo) e calcula a média de DIAS_PERM em cada grupo. A unidade de análise é a internação, não a pessoa única, o que é adequado para a pergunta tal como formulada. Não há joins que possam duplicar linhas nem filtros temporais ou clínicos não solicitados; o resultado cobre as internações disponíveis na base.

### GT064 · Corrected · amostra

Quantas internações com idade acima de 60 anos?

A consulta conta linhas de `internacao` — uma por AIH — com `IDADE > 60`. O catálogo confirma que `IDADE` está em anos completos; portanto, o filtro corresponde à intenção, sem necessidade de conversão ou ajuste. A contagem observada difere da estimativa nas notas da referência, mas isso, por si só, não demonstra erro semântico.

Expectativa na nota original — ~4,791,849
Execução da candidata revisada — 1 linha(s). Prévia: [[51891023]].

Conferência — A pergunta final é idêntica à original e o SQL corresponde diretamente: conta linhas da tabela `internacao` com `IDADE > 60`. Como cada linha representa uma AIH/internação, `COUNT(*)` mede internações, não pessoas únicas. `IDADE` está normalizada em anos, então o filtro significa idade acima de 60 anos. Não há joins, denominadores, recortes temporais ou filtros adicionais que alterem o escopo pedido.

### GT065 · Unverifiable

Qual o nível de instrução dos pacientes internados?

Redação examinada — Qual a distribuição dos níveis de instrução informados e classificados entre os pacientes internados?

A pergunta original foi preservada como distribuição dos níveis classificados, excluindo instrução não informada (código 0). A dimensão cobre os códigos 1 a 4; outros códigos presentes no fato não têm rótulo nela. O LEFT JOIN candidato os manteria em um grupo sem descrição, misturando registros não classificados à distribuição rotulada.

### GT066 · Corrected · amostra

Qual o total de internações por ano?

Redação examinada — Qual o total de internações por ano de entrada (data de internação)?

A consulta original agrupava pela data de internação (DT_INTER), enquanto a candidata usa a data de saída (DT_SAIDA), alterando a convenção temporal. O texto foi esclarecido para preservar a intenção original; a ordenação decrescente por volume foi mantida.

Conferência — A pergunta final esclarece razoavelmente que o ano é o da data de entrada, e o SQL usa year(DT_INTER), portanto responde a essa interpretação. Como cada linha de internacao corresponde a uma AIH/internação, COUNT(*) conta internações sem duplicação por joins. A base cobre 2008–2025, compatível com as 18 linhas; ordenar pelos totais, em vez de pelo ano, não altera os valores.

### GT067 · Corrected · amostra

Qual a quantidade de internações por especialidade?

A consulta conta as linhas de `internacao`, cuja granularidade é uma AIH por linha, e agrupa pelo domínio de `internacao.ESPEC`. Os rótulos do CASE correspondem aos valores desse campo; não usa a dimensão `especialidade`, que tem uma codificação diferente.

Conferência — A pergunta pede a quantidade de internações por especialidade, e o SQL conta linhas de `internacao`, cuja unidade é uma AIH/internação, agrupando pelo código `ESPEC`. Os rótulos do CASE correspondem ao domínio de especialidade do leito usado nessa coluna; não há junção indevida com a dimensão `especialidade`, que teria codificação diferente. A consulta não impõe filtros temporais ou clínicos não pedidos, e o conjunto de 16 categorias é compatível com o domínio documentado. A resposta representa internações, não pessoas únicas.

### GT068 · Corrected · amostra

Quais são os 10 procedimentos mais comuns?

Redação examinada — Quais são os 10 procedimentos mais comuns entre as internações, contando cada internação uma única vez por procedimento?

A redação esclarece a unidade de contagem. O SQL conta AIHs distintas por código de procedimento, evitando duplicar internações com linhas repetidas na tabela de procedimentos, e inclui os rótulos dos códigos presentes apenas em `procedimentos_manuais`.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta esclarecida pede os procedimentos mais frequentes contando cada internação uma vez por procedimento. O SQL usa internacao_procedimento, conta COUNT(DISTINCT ip.N_AIH) e agrupa pelo código PROC_REA, evitando que linhas repetidas do mesmo procedimento na AIH inflem a contagem ou que códigos distintos com o mesmo rótulo sejam fundidos. Os LEFT JOINs usam as dimensões de procedimentos e seu complemento manual sem excluir códigos sem rótulo; não há filtros temporais ou outros recortes não pedidos. O resultado conta internações, não pessoas únicas, de acordo com a unidade solicitada.

### GT069 · Corrected · amostra

Quais são os 10 principais CIDs de entrada nas internações?

Redação examinada — Quais são os 10 códigos CID-10 de diagnóstico principal mais frequentes nas internações?

A consulta candidata conta as internações e seleciona corretamente os diagnósticos principais mais frequentes. O LEFT JOIN preserva códigos sem correspondência em cid, e o agrupamento pelo código evita fundir CIDs que compartilham descrição. Ajustei a pergunta para explicitar que se trata dos códigos CID-10; não alterei o SQL.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A interpretação de “CIDs de entrada” como códigos de diagnóstico principal é razoável e está explicitada na pergunta final. O SQL conta linhas de `internacao`, cuja unidade é uma AIH/internação, agrupa pelo código e pela descrição e usa `LEFT JOIN` para preservar internações mesmo se faltar rótulo na dimensão. Ordenar pela contagem e limitar a 10 responde ao pedido, sem filtros ou recortes temporais não solicitados. O resultado representa internações, não pessoas únicas.

### GT070 · Invalid

Quais os 10 motivos mais comuns de internação para pacientes indígenas?

Redação examinada — Quais são os 10 diagnósticos principais mais frequentes nas internações de pacientes indígenas?

A intenção original usa o diagnóstico principal como medida de “motivo”. A pergunta foi explicitada para evitar sugerir que a base registra uma causa mais ampla. O LEFT JOIN apenas com cid deixa de rotular 2.732 códigos existentes em cid_manuais e os agrupa indevidamente em uma categoria nula; a consulta passa a incluir essas descrições. A contagem é de internações (uma linha por AIH), e RACA_COR = 5 identifica pacientes indígenas.

Conferência — A interpretação revisada — os diagnósticos principais mais frequentes entre internações com RACA_COR = 5 — é compatível com a pergunta original. O filtro identifica internações classificadas como indígenas, e COUNT(*) conta internações, não pessoas únicas; isso é adequado ao escopo explicitado pela pergunta revisada. Porém, o SQL agrupa apenas pela descrição. Como descrições CID podem corresponder a códigos distintos, esse agrupamento funde diagnósticos diferentes e pode alterar o ranking dos 10 mais frequentes. A junção com as dimensões é feita por código e não aparenta multiplicar linhas, mas isso não corrige a fusão no GROUP BY.

### GT071 · Invalid

Qual é a raça que apresenta maior número de mortes registradas?

A consulta conta AIHs com óbito e compara as categorias de raça/cor descritas na dimensão. O código 99, sem informação, não corresponde a uma raça e fica fora da comparação pelo INNER JOIN; isso é compatível com a pergunta. Cada linha de internacao representa uma AIH, portanto a contagem não é multiplicada por joins.

Conferência — O filtro MORTE=true e a contagem por AIH são adequados para mortes registradas durante internações, mas o INNER JOIN com raca_cor exclui RACA_COR=99 («Sem informação»), presente em 22,9% das internações. Assim, o resultado não cobre todas as mortes e não permite assegurar que «Branca» seja a categoria com maior contagem. A unidade contada é internação/AIH, não pessoas únicas.

### GT072 · Corrected · amostra

Qual o total de internações para o estado do Maranhão e para o estado do Rio Grande do Sul?

Redação examinada — Qual o total de internações de residentes no Maranhão e no Rio Grande do Sul, considerando o estado de residência do paciente?

A consulta usa MUNIC_RES, portanto classifica as internações pelo estado de residência do paciente, não pelo local do hospital. A pergunta foi ajustada para explicitar essa convenção e manter a intenção original. A contagem por N_AIH corresponde ao total de internações; o SQL candidato não precisa ser substituído.

Expectativa na nota original — RS ~11,759,695 / MA ~6,609,160. RS dominates due to database origin (SIH-RS coverage).
Execução da candidata revisada — 2 linha(s). Prévia: [['MA', 7794187], ['RS', 13478037]].

Conferência — A pergunta esclarece que o estado é o de residência, e o SQL usa corretamente MUNIC_RES ligado à chave municipal de seis dígitos. COUNT(N_AIH) conta internações (uma AIH por linha), não pessoas únicas; não há junções multiplicadoras. O INNER JOIN exclui códigos de regiões administrativas do DF, mas isso não afeta os recortes MA e RS. O período abrange a base disponível, de 2008 a 2025.

### GT075 · Corrected · amostra

Quantas mortes foram registradas em cada um dos estados MA e no RS?

Redação examinada — Quantas internações com óbito foram registradas entre pacientes residentes no Maranhão (MA) e no Rio Grande do Sul (RS), separadas por estado de residência, no período disponível (altas de 2008 a 2025)?

A consulta conta AIHs com MORTE = true, não pessoas ou eventos de óbito únicos, e atribui o estado pela residência do paciente. O INNER JOIN não exclui registros de MA ou RS. O período disponível inclui 2025, que está incompleto; os totais devem ser interpretados com essa ressalva.

Expectativa na nota original — RS ~608,450 / MA ~152,427.
Execução da candidata revisada — 2 linha(s). Prévia: [['RS', 700133], ['MA', 190961]].

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta esclarecida define a unidade como internações com MORTE=true e a geografia como residência; COUNT(*) conta internações, não pessoas únicas, o que corresponde ao pedido esclarecido. O JOIN usa corretamente MUNIC_RES com CO_MUNICIPIO_6D, e as perdas conhecidas desse JOIN são códigos do DF, não MA ou RS. Sem filtro temporal, a consulta inclui todo o período disponível na base, de 2008 a 2025; os dados de 2025 estão incompletos no fim do ano, ressalva que deve acompanhar a interpretação dos resultados.

### GT076 · Ambiguous

Quais são os 10 municípios que atendem mais pacientes?

Redação examinada — Quais são os 10 municípios de localização dos estabelecimentos que atendem mais internações do SUS?

A pergunta especifica a localização do atendimento, e a consulta usa o município do estabelecimento (hospital.MUNIC_MOV), não o município de residência. Conta internações por AIH, e o tratamento dos códigos das regiões administrativas do DF permite atribuí-los a Brasília.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta original pede os municípios que atendem mais “pacientes”, o que pode significar pessoas únicas. O SQL conta internações (AIHs), e uma pessoa pode aparecer em várias internações; esta base não permite identificar pessoas únicas. A pergunta final explicita “mais internações”, tornando o SQL coerente com essa interpretação, mas não equivalente sem ambiguidade à pergunta original. Os joins também são adequados para localizar o estabelecimento: CNES casa integralmente e os códigos de regiões administrativas do DF são encaminhados a Brasília.

### GT077 · Corrected · amostra

Qual a média de dias de internação por município?

Redação examinada — Qual é a média de dias de internação por município de residência do paciente? Apresente os municípios separadamente, sem agrupar municípios de mesmo nome.

A consulta candidata usa a residência do paciente, conforme a intenção original, mas o INNER JOIN exclui internações com códigos de residência ausentes da dimensão (incluindo regiões administrativas do DF). Além disso, agrupar apenas pelo nome pode fundir municípios homônimos. O LEFT JOIN e o agrupamento pelo código preservam essas internações e distinguem os municípios.

Conferência — A pergunta esclarecida especifica município de residência, e o SQL usa corretamente MUNIC_RES, preservando também códigos sem correspondência na dimensão com LEFT JOIN. DIAS_PERM e AVG respondem à média de dias por internação; agrupar pelo código municipal mantém municípios de mesmo nome separados. A média é por AIH/internação, não por pessoa única. O cálculo inclui todo o período disponível (2008–2025), embora o fim de 2025 esteja incompleto; códigos de regiões administrativas do DF sem rótulo na dimensão permanecem separados pelo código.

### GT078 · Corrected · amostra

Quais são os 10 principais motivos de internação para pacientes com menos de 18 anos, entre 18 e 64 anos, e acima de 64 anos?

A consulta conta internações por faixa etária e diagnóstico principal, preservando códigos CID distintos mesmo quando compartilham a mesma descrição. IDADE está registrada em anos completos; portanto, as faixas correspondem a menos de 18, 18–64 e 65 anos ou mais. O LEFT JOIN evita excluir diagnósticos sem correspondência na dimensão CID. ROW_NUMBER limita o resultado a dez diagnósticos por faixa, como solicitado.

Conferência — A consulta responde à pergunta contando internações por diagnóstico principal (uma interpretação adequada de “motivos de internação”) e selecionando os 10 diagnósticos mais frequentes em cada faixa. As faixas estão corretas: IDADE < 18, 18–64 e 65 ou mais; IDADE já está em anos completos neste arquivo. COUNT(*) mede internações, não pessoas únicas, o que é compatível com a pergunta. O LEFT JOIN preserva diagnósticos sem correspondência em cid, e o agrupamento pelo código DIAG_PRINC evita fundir códigos por descrições compartilhadas. Não há filtro temporal nem outro recorte não solicitado.

### GT079 · Unverifiable

Quais são os 10 procedimentos mais comuns nas cidades do RS?

Redação examinada — Quais são os 10 procedimentos mais frequentes nas internações realizadas em estabelecimentos localizados no Rio Grande do Sul?

A consulta candidata filtrava pelo município de residência, alterando a intenção expressa na consulta original, que usa o local do estabelecimento. Também trocava a contagem de linhas de procedimentos por AIHs distintas. A versão corrigida explicita o local da internação, preserva a contagem por linha e contempla códigos presentes apenas em procedimentos_manuais.

### GT080 · Corrected

Quantas mortes foram registradas no estado do RS?

Redação examinada — Quantos óbitos em internações de pacientes residentes no estado do RS foram registrados?

A consulta filtra o estado pelo município de residência do paciente (MUNIC_RES), não pelo local do hospital. A pergunta foi esclarecida para explicitar essa convenção e que a contagem é de óbitos registrados em internações. O SQL candidato corresponde a essa intenção; como cada linha representa uma AIH, a contagem é de internações com óbito, não necessariamente de pacientes únicos.

Conferência — A pergunta final especifica pacientes residentes no RS, então MUNIC_RES e o filtro mu.SG_UF = 'RS' são adequados; essa é uma interpretação razoável de “no estado” na pergunta original. MORTE = true conta óbitos durante a internação. Como cada linha de internacao é uma AIH, o resultado conta internações com óbito, não pessoas únicas. A junção com municipios não duplica registros; o INNER JOIN pode excluir códigos sem correspondência, mas a perda documentada é de regiões administrativas do DF, não do RS. O total abrange os registros disponíveis de 2008 a 2025; os últimos meses de 2025 estão incompletos, portanto não representa um período anual completo.

### GT081 · Corrected · amostra

Quais são os 5 procedimentos mais realizados para cada sexo?

Redação examinada — Para cada sexo, quais são os cinco procedimentos registrados no maior número de internações? Conte cada internação uma única vez por procedimento.

Explicitada a unidade usada pela referência, que deduplica a AIH por procedimento.

Conferência — Explicitada a unidade usada pela referência, que deduplica a AIH por procedimento. Conferidos o SQL e o resultado para a redação final.

### GT082 · Unverifiable

Quais são os 3 diagnósticos principais mais comuns entre pacientes com mais de 60 anos no estado de MA e no estado do RS?

Redação examinada — Quais são os três diagnósticos principais mais comuns, por número de internações do SUS, entre pessoas com mais de 60 anos residentes no MA e no RS? Apresente o resultado separadamente para cada estado.

A tabela registra internações (AIHs), não pacientes identificáveis; a pergunta foi ajustada para expressar a unidade que a contagem realmente mede. MA e RS são definidos pela residência do paciente, convenção agora explicitada. Agrupar apenas pela descrição pode combinar códigos diagnósticos diferentes; o SQL agrupa pelo código CID e usa a descrição como rótulo. O LEFT JOIN preserva diagnósticos ausentes da dimensão cid, e o código CID desempata de forma determinística quando houver contagens iguais.

Conferência — A pergunta esclarecida e o SQL são semanticamente alinhados: contam internações (uma linha por AIH), usam o diagnóstico principal, idade em anos > 60 e município de residência para MA e RS, sem tratar internações como pessoas únicas. Porém, a saída informada é inconsistente: `row_count` é 6, mas só há 5 linhas exibidas; além disso, o SQL necessariamente retorna três posições por estado se houver ao menos três diagnósticos, e a saída mostra apenas duas para RS. Assim, não é possível validar o resultado apresentado. O recorte temporal abrange toda a base (2008–2025), com 2025 incompleto.

### GT083 · Unverifiable

Qual é a taxa de mortalidade por nível de instrução no estado do RS, considerando apenas grupos com mais de 1000 internações?

Redação examinada — Qual é a taxa de mortalidade por nível de instrução entre as internações de pacientes residentes no estado do RS, considerando apenas níveis com mais de 1.000 internações?

A consulta calcula a taxa por AIH e usa residência para atribuir o estado, mas a pergunta não especificava se RS se referia à residência ou ao local da internação; esclareci essa convenção no texto. O filtro original também admitia códigos de instrução sem rótulo na dimensão, que poderiam ser agrupados como nível NULL; restrinjo a análise aos códigos 1–4 documentados.

### GT084 · Unverifiable

Quais são os 3 procedimentos mais comuns entre internações que resultaram em óbito para cada faixa etária: menor de 18, 18 a 64, e 65 ou mais?

Redação examinada — Quais são os 3 procedimentos mais comuns entre internações que resultaram em óbito em cada faixa etária — menor de 18 anos, 18 a 64 anos e 65 anos ou mais? Em caso de empate, use a ordem crescente do código SIGTAP.

A candidata conta AIHs distintas por procedimento, evitando contar linhas repetidas da tabela de procedimentos como internações diferentes, e usa a idade em anos e o indicador de óbito adequadamente. Porém, a junção interna com procedimentos exclui códigos que só existem em procedimentos_manuais; a consulta corrigida inclui esses códigos. O código SIGTAP também distingue procedimentos que possam compartilhar o mesmo nome, e fornece desempate determinístico para o limite do top 3.

Conferência — A pergunta reformulada preserva o sentido original e o desempate pelo código SIGTAP é um esclarecimento razoável. O SQL também é semanticamente adequado: usa MORTE para internações com óbito, IDADE já expressa em anos para as faixas pedidas e COUNT(DISTINCT N_AIH) para contar internações por procedimento, sem inflar contagens pelas linhas repetidas de procedimentos. Porém, o resultado fornecido é inconsistente: row_count informa 9 linhas, mas são exibidas apenas 5, faltando a faixa menor de 18 e uma terceira linha para 65 ou mais. Assim, não é possível verificar que a saída apresentada corresponde integralmente à execução.

### GT085 · Corrected

Qual a taxa de mortalidade hospitalar por especialidade médica?

Redação examinada — Qual é a taxa de mortalidade hospitalar por especialidade do leito registrada na AIH, considerando as internações disponíveis na base?

A coluna ESPEC representa a especialidade do leito no padrão da AIH, não a especialidade médica. O SQL candidato usa corretamente os códigos e rótulos de ESPEC e calcula a proporção de internações com óbito; a redação foi esclarecida para refletir esse construto.

Conferência — A pergunta esclarecida define explicitamente a unidade como internações e a especialidade como a especialidade do leito registrada na AIH. O SQL usa `internacao.ESPEC` e os rótulos correspondentes ao domínio da AIH, sem o join incorreto com a dimensão `especialidade`. `AVG(MORTE::INT) * 100` calcula a proporção de internações com óbito em cada categoria, usando como denominador todas as internações daquela categoria na base disponível. Não há joins que dupliquem linhas nem filtros temporais que reduzam a cobertura. A métrica é mortalidade por internação, não por pessoa única; essa unidade é compatível com a pergunta esclarecida.

### GT086 · Unverifiable

Quais são os 3 hospitais com maior custo médio de UTI por estado (MA e RS)?

Redação examinada — Quais são os 3 hospitais com maior custo médio registrado de UTI por internação, no Maranhão e no Rio Grande do Sul, considerando o estado do estabelecimento e apenas internações com valor de UTI positivo? Em caso de empate, desempate pelo código CNES.

A consulta candidata calcula a média de VAL_UTI positivo por estabelecimento, mas identifica o hospital apenas pelo nome; inclui o CNES para identificar cada estabelecimento e define desempate determinístico. O filtro de mais de 100 internações da consulta original não está especificado na pergunta e é um corte arbitrário, então foi removido. A redação explicita que a UF é a do estabelecimento e que a média considera somente internações com valor de UTI positivo.

### GT087 · Corrected · amostra

Qual a evolução anual da taxa de mortalidade por estado (MA e RS)?

Redação examinada — Qual a evolução anual da taxa de mortalidade por UF de residência do paciente (MA e RS), considerando o ano de internação?

A consulta candidata usa o ano da alta (DT_SAIDA), mas a intenção original especifica o ano da entrada (DT_INTER). Também esclareci que “estado” se refere à UF de residência, pois a consulta original associa a internação ao município de residência. A taxa é calculada sobre AIHs, a granularidade de internacao.

Conferência — A pergunta final esclarece de forma compatível que a UF é a de residência e que o ano é o da entrada (DT_INTER), como implementado. A consulta calcula, para cada UF e ano, óbitos durante a internação (MORTE) divididos pelo total de internações desse grupo, em percentual. A junção com municipios usa a chave correta; a cobertura ausente indicada no esquema afeta códigos de regiões administrativas do DF, não MA ou RS. O resultado é uma taxa entre internações, não uma taxa populacional nem uma contagem de pessoas únicas.

### GT088 · Invalid

Quais são os 5 municípios com maior percentual de internações em UTI (com mais de 5000 internações)?

Redação examinada — Quais são os 5 municípios de residência com maior percentual de internações em UTI, considerando apenas municípios com mais de 5.000 internações?

A intenção original usa o município de residência, não o município do hospital; a pergunta agora deixa essa convenção explícita. MARCA_UTI > 0 identifica internações com uso de UTI, enquanto VAL_UTI > 0 indica valor de UTI faturado e não é o indicador apropriado para o construto. A contagem é por AIH. O agrupamento pelo código municipal evita combinar municípios distintos com o mesmo nome; a UF é apenas informativa.

Conferência — A métrica e a unidade de análise são adequadas: MARCA_UTI > 0 identifica uso de UTI, e o percentual usa internações como denominador, não pessoas únicas. O filtro HAVING COUNT(*) > 5000 também corresponde ao limite pedido. Porém, o INNER JOIN com municipios exclui internações de residência registradas nos códigos 5300xx das regiões administrativas do DF (cerca de 1,26 milhão de linhas); isso pode subcontar a área de Brasília e altera a cobertura da comparação. O SQL considera todo o período disponível, 2008–2025, incluindo o fim de 2025 incompleto, sem explicitar esse escopo.

### GT089 · Corrected · amostra

Quais são os 10 hospitais com maior taxa de mortalidade obstétrica (com mais de 500 internações obstétricas)?

Redação examinada — Quais são os 10 hospitais com maior percentual de óbitos durante internações em leitos obstétricos, entre os hospitais com mais de 500 internações obstétricas?

A consulta corresponde ao construto indicado: considera leitos obstétricos (ESPEC = 2), calcula óbitos durante a internação sobre o total dessas internações por hospital e aplica o limite de mais de 500. A redação foi esclarecida porque “mortalidade obstétrica” poderia ser entendida como óbitos por causas maternas; MORTE registra óbito durante a internação, não sua causa.

Conferência — A pergunta reformulada esclarece que a métrica é o percentual de internações com óbito durante a internação, não uma taxa de causa específica de morte. O SQL é semanticamente consistente: ESPEC = 2 identifica leitos obstétricos; MORTE mede óbito durante a internação; AVG(MORTE::INT) × 100 calcula o percentual sobre as internações de cada CNES; e HAVING COUNT(*) > 500 aplica o limite pedido. O vínculo por CNES identifica o hospital onde ocorreu o atendimento. A unidade contada é internação, não pessoa única. O recorte usa toda a cobertura da base, 2008–2025; os dados de 2025 são incompletos, embora isso não contradiga um período explicitamente pedido, pois não há nenhum.

### GT090 · Unverifiable

Quais são os 10 diagnósticos com maior média de dias de internação (com mais de 10000 casos)?

Redação examinada — Quais são os 10 diagnósticos principais, agrupados por código CID-10, com maior média de dias de internação entre os códigos com mais de 10.000 internações?

Agrupar apenas pela descrição pode fundir códigos CID-10 distintos com o mesmo rótulo, alterando as contagens e o ranking. A pergunta foi explicitada como agrupamento por código, mantendo a intenção de comparar diagnósticos principais. A dimensão cid não contém todos os códigos do fato; cid_manuais complementa as descrições, e os LEFT JOINs preservam as internações.

### GT091 · Ambiguous

Quais são os 5 hospitais mais eficientes em custo por dia de internação (com mais de 1000 internações)?

Redação examinada — Quais são os 5 hospitais com menor custo total faturado por dia de internação, considerando hospitais com mais de 1.000 internações?

A consulta calcula, por CNES, o valor total faturado dividido pela soma dos dias de permanência, e considera hospitais com mais de 1.000 AIHs. O JOIN por CNES não multiplica linhas. O resultado pode conter menos de cinco hospitais quando menos de cinco atendem aos critérios; a execução retornou quatro. A redação explicita que “eficiência” está sendo entendida como menor custo faturado por dia, sem alterar a consulta.

Conferência — A métrica — soma de VAL_TOT dividida pela soma de DIAS_PERM por hospital — corresponde ao custo total faturado por dia, e a junção por CNES não duplica internações. Porém, o filtro VAL_TOT IS NOT NULL é aplicado antes de HAVING COUNT(*) > 1000; assim, o limite pode contar apenas internações com VAL_TOT informado, em vez de todas as internações do hospital, como pede a pergunta. Além disso, o cálculo agrega 2008–2025 em valores nominais, sem ajuste pela inflação; o resultado é custo nominal médio por dia no período, não uma comparação de eficiência ajustada temporalmente.

### GT092 · Ambiguous

Quais são as 5 combinações mais frequentes de diagnóstico e especialidade entre homens com mais de 60 anos?

Redação examinada — Quais são as 5 combinações mais frequentes de diagnóstico principal e especialidade do leito registrada na AIH entre pacientes do sexo masculino com mais de 60 anos?

A consulta candidata respeita o domínio de ESPEC da AIH e não o junta à dimensão especialidade, cujos códigos têm outro significado. Ela também agrupa por código de diagnóstico e usa junção à esquerda com CID, evitando excluir diagnósticos sem correspondência nessa dimensão. Especifiquei a especialidade do leito registrada na AIH para eliminar a ambiguidade de “especialidade”; a consulta candidata já implementa esse construto e usa IDADE, definida em anos completos.

Conferência — O SQL é adequado para contar combinações por internação (uma AIH por linha): usa sexo masculino (SEXO = 1), idade em anos completos maior que 60, diagnóstico principal e o domínio correto de especialidade do leito em ESPEC. Porém, a pergunta fala em combinações entre pacientes, o que pode significar pessoas únicas. O SIHRD9 não identifica pessoas únicas; COUNT(*) conta internações, podendo contar a mesma pessoa mais de uma vez. Portanto, o resultado só responde sem ambiguidade se a unidade pretendida for internação/AIH.

### GT093 · Corrected

Em qual ano ocorreu o maior número de mortes em cada estado (MA e RS)?

Redação examinada — Em qual ano de internação ocorreu o maior número de óbitos de pacientes residentes no Maranhão (MA) e no Rio Grande do Sul (RS)? Retorne todos os anos empatados, se houver.

A consulta candidata usa o ano da alta (DT_SAIDA), enquanto a intenção original usa o ano da internação (DT_INTER). A pergunta foi esclarecida para explicitar também que o estado é definido pela residência do paciente. RANK retorna todos os anos empatados no máximo, em vez de selecionar arbitrariamente apenas um.

Conferência — A pergunta final especifica o ano de internação e pacientes residentes em MA/RS, correspondendo a year(DT_INTER) e ao vínculo por MUNIC_RES. MORTE = true conta internações com óbito durante a internação; como cada linha da tabela internacao é uma AIH única, não representa necessariamente pessoas únicas nem identifica a data exata do óbito. O INNER JOIN não perde cobertura relevante para esses estados, e RANK() retorna todos os anos empatados no máximo.

### GT094 · Valid · amostra

Quantas nacionalidades estão cadastradas?

A consulta conta as linhas da dimensão nacionalidade, que contém 332 registros. A nota original que menciona 333 está desatualizada; a consulta candidata e a pergunta estão corretas.

Expectativa na nota original — 333 nationalities.
Execução da candidata revisada — 1 linha(s). Prévia: [[332]].

Conferência — A pergunta pede a quantidade de nacionalidades cadastradas, e `nacionalidade` é a dimensão cadastral de nacionalidades no SIHRD9, com 332 linhas. `COUNT(*)` conta essas entradas e o resultado informado é 332.

### GT095 · Corrected · amostra

Quantas categorias de raça/cor estão cadastradas?

Redação examinada — Quantas categorias de raça/cor estão cadastradas na tabela de referência?

A tabela de referência contém 5 categorias, conforme o catálogo. A pergunta original pode ser entendida como incluindo todos os códigos usados no fato, mas o código 99 («Sem informação») não está cadastrado na dimensão; a contagem da tabela responde à intenção de contar categorias cadastradas. O SQL candidato é executável e já retorna essa contagem, sem necessidade de alteração.

Expectativa na nota original — 7 categories (Branca, Preta, Parda, Amarela, Indigena, Sem informacao, Nao declarada).
Execução da candidata revisada — 1 linha(s). Prévia: [[5]].

Conferência — A pergunta final esclarece que a contagem é das categorias cadastradas na tabela de referência. `raca_cor` é a dimensão correspondente e contém cinco categorias (códigos 1 a 5); `COUNT(*)` retorna esse total. O código 99, «Sem informação», existe no fato, mas não na dimensão, e não integra a contagem solicitada.

### GT096 · Corrected · amostra

Quantos tipos de vínculo previdenciário existem?

Redação examinada — Quantos tipos de vínculo previdenciário estão listados na dimensão?

A consulta candidata é executável e conta corretamente as 6 linhas da dimensão. Porém, a dimensão lista apenas os vínculos codificados de 1 a 6; o fato também contém o código 0, que significa não informado e não é um tipo de vínculo listado. A redação foi ajustada para deixar claro que a pergunta se refere à dimensão, sem alterar a intenção de contar os tipos nela disponíveis.

Expectativa na nota original — 7 types (Aposentado, Empregado, etc.).
Execução da candidata revisada — 1 linha(s). Prévia: [[6]].

Conferência — A pergunta final esclarece razoavelmente que se contam os tipos listados na dimensão, não as internações com cada vínculo. `vincprev` é a dimensão correta e contém seis tipos; `COUNT(*)` retorna esse total sem joins, filtros ou problemas de cobertura relevantes para o escopo pedido.

### GT097 · Valid · amostra

Quantos níveis de instrução estão cadastrados?

A consulta conta os registros da dimensão `instrucao`, que possui 4 níveis cadastrados. O resultado esperado de 12 nas notas originais não corresponde ao catálogo atual.

Expectativa na nota original — 12 education levels.
Execução da candidata revisada — 1 linha(s). Prévia: [[4]].

Conferência — A pergunta pede a quantidade de níveis cadastrados, e `instrucao` é a dimensão que lista os níveis disponíveis: quatro valores (1 a 4). `COUNT(*)` conta esses registros cadastrais, não internações; o resultado 4 é consistente com o escopo da pergunta.

### GT098 · Valid

Quantos municípios estão cadastrados no total?

O filtro por SG_UF não faz parte da intenção de contar todos os municípios cadastrados. Embora a consulta candidata retorne 5.571 neste catálogo, a condição é desnecessária e pode excluir registros em outros dados.

Expectativa na nota original — 5571 municipalities.
Execução da candidata revisada — 1 linha(s). Prévia: [[5571]].

Conferência — A pergunta pede o total de municípios cadastrados, e `municipios` é a dimensão cadastral correspondente, com 5.571 linhas. `COUNT(*)` sem filtros conta todo esse escopo, de modo que a pergunta e o SQL são semanticamente equivalentes.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT099 · Corrected

Qual o total gasto em internações de UTI?

Redação examinada — Qual foi o valor total faturado pelas internações que utilizaram UTI, considerando todo o valor da internação?

A pergunta pede o gasto das internações com UTI, incluindo todos os componentes. Soma monetária reexecutada em centavos (DECIMAL).

Expectativa na nota original — ~R$9.36 billion.
Execução da candidata revisada — 1 linha(s). Prévia: [[174226967528.23]].

Conferência — A pergunta final esclarece razoavelmente que se deseja somar o valor total da AIH para internações que utilizaram UTI. O SQL é semanticamente equivalente: MARCA_UTI > 0 identifica uso de UTI e VAL_TOT soma o valor integral faturado de cada internação, sem confundi-lo com VAL_UTI, que é apenas o valor faturado de UTI. A unidade contada é a internação/AIH, não pessoas únicas; não há joins que possam duplicar linhas. Como o pedido abrange todo o período, não há filtro temporal indevido. A expressão “todo o valor da internação” distingue o objetivo do gasto apenas com UTI.

### GT100 · Corrected · amostra

Qual o maior valor de serviço profissional registrado em uma internação?

A consulta calcula o máximo de VAL_SP na tabela internacao, que tem uma linha por AIH. O filtro de nulos é compatível com a agregação e não altera o resultado.

Expectativa na nota original — ~R$66,078.14.
Execução da candidata revisada — 1 linha(s). Prévia: [[72642.67]].

Conferência — A pergunta pede o maior valor de serviço profissional registrado em uma internação, e o SQL calcula MAX(VAL_SP) diretamente na tabela internacao, cuja unidade é uma AIH/internação. A tabela e a coluna existem no schema; não há junções que possam duplicar linhas, nem filtros de período ou de população não solicitados. O filtro de não nulos é compatível com a busca do maior valor disponível. O resultado apresentado é uma única agregação.

### GT101 · Corrected · amostra

Qual a maior permanência hospitalar registrada?

Redação examinada — Qual foi o maior número de dias de permanência registrado em uma internação?

A tabela correta é `internacao`, e `DIAS_PERM` mede dias de permanência por AIH. O SQL candidato retorna 364; portanto, a nota original que afirma resultado de 363 está incorreta. A pergunta foi ajustada para explicitar que se trata do maior valor registrado no campo, sem alterar o construto.

Expectativa na nota original — 363 days.
Execução da candidata revisada — 1 linha(s). Prévia: [[364]].

Conferência — A pergunta final preserva o sentido da original e explicita corretamente a unidade: maior permanência registrada em uma internação. O SQL consulta o fato `internacao`, cuja granularidade é uma AIH/internação, e `MAX(DIAS_PERM)` retorna o maior número de dias observado sem alterar a unidade nem introduzir duplicação por joins. Não há filtros, recortes temporais ou denominadores indevidos; 364 dias está dentro do intervalo documentado de `DIAS_PERM` (0–364).

### GT102 · Valid

Quantos municípios estão no estado do Maranhão?

A intenção, o filtro por SG_UF = 'MA' e a contagem da dimensão municipios estão alinhados. A consulta retorna 217 municípios, conforme a referência.

Expectativa na nota original — 217 municipalities in MA.
Execução da candidata revisada — 1 linha(s). Prévia: [[217]].

Conferência — A pergunta pede uma contagem cadastral de municípios no Maranhão. A tabela `municipios` contém municípios e suas siglas de UF; filtrar `SG_UF = 'MA'` e contar as linhas corresponde ao escopo pedido. Não há joins, denominadores ou recortes temporais que possam gerar duplicação ou perda de cobertura, e o resultado informado é 217.

### GT103 · Corrected · amostra

Quantos estados distintos estão cobertos pelo banco de dados?

Redação examinada — Quantas unidades da Federação (UF) distintas estão representadas na dimensão de municípios?

A pergunta original pretende contar as UFs representadas em municipios. O JOIN proposto restringe a contagem às UFs associadas a internações com código de residência correspondente e, portanto, altera o escopo sem necessidade. A dimensão contém 27 UFs; “unidades da Federação” evita tratar o Distrito Federal como estado.

Expectativa na nota original — 28 states (all Brazilian states present in the dataset).
Execução da candidata revisada — 1 linha(s). Prévia: [[27]].

Conferência — A pergunta final preserva o sentido da original e explicita um escopo razoável: contar UFs distintas representadas na dimensão `municipios`. O SQL consulta essa dimensão e conta `DISTINCT SG_UF`; não há joins, filtros nem risco material de duplicação ou de perda de cobertura. O resultado 27 é coerente com o dicionário, que informa 27 UFs válidas em `municipios`.

### GT104 · Corrected

Quantas internações tiveram cobrança de serviço hospitalar?

VAL_SH representa o valor dos serviços hospitalares; filtrar por VAL_SH > 0 identifica internações com valor cobrado. A tabela internacao tem uma linha por AIH, então COUNT(*) conta internações sem multiplicação por junções. A nota original sobre o resultado é incompatível com a execução e não altera a semântica da consulta.

Expectativa na nota original — ~18,381,977 admissions (~99.7% of total).
Execução da candidata revisada — 1 linha(s). Prévia: [[211440122]].

Conferência — A unidade de análise é a internação/AIH, com uma linha única por N_AIH; portanto, COUNT(*) conta internações sem duplicação. VAL_SH é o valor dos serviços hospitalares, e filtrar VAL_SH > 0 corresponde a contar internações com valor de serviço hospitalar lançado. O SQL usa tabela e coluna válidas e não acrescenta filtros ou perdas de cobertura.

### GT105 · Corrected · amostra

Quantas internações ocorreram em fins de semana (sábado e domingo)?

Redação examinada — Quantas internações tiveram entrada em fins de semana (sábado e domingo)?

A redação explicita que o recorte é pela data de entrada, como determina a consulta original. O SQL candidato usa corretamente DT_INTER e conta as internações sem multiplicação por junções.

Expectativa na nota original — ~3,646,287 weekend admissions (~19.8% of total).
Execução da candidata revisada — 1 linha(s). Prévia: [[42568836]].

Conferência — A pergunta final esclarece razoavelmente “ocorreram” como internações com entrada no fim de semana. O SQL usa DT_INTER e EXTRACT(DOW), em que 0 e 6 correspondem a domingo e sábado no DuckDB, respectivamente. COUNT(*) conta internações, pois cada linha de internacao corresponde a uma AIH única. Não há filtro temporal nem junção que restrinja a cobertura; o resultado abrange as internações disponíveis na base. A condição de não nulidade é redundante, mas não altera o resultado.

### GT106 · Corrected · amostra

Qual o custo médio de internação por especialidade médica?

Redação examinada — Qual é o custo médio das internações por especialidade do leito registrada na AIH?

A consulta candidata usa os códigos e rótulos do domínio de internacao.ESPEC, apropriado para agrupar por especialidade do leito. A dimensão especialidade não deve ser usada: sua codificação é diferente e produziria rótulos incorretos. A redação foi ajustada para explicitar o que o dado mede; ela não representa necessariamente a especialidade médica do profissional.

Conferência — A pergunta final esclarece razoavelmente que a especialidade é a do leito registrada na AIH, correspondente a internacao.ESPEC; o CASE usa os rótulos corretos, sem juntar à dimensão incompatível `especialidade`. AVG(VAL_TOT) calcula o valor médio total faturado por internação, e o agrupamento permanece na granularidade de uma AIH, sem joins que dupliquem registros. Não há denominador adicional nem filtros não pedidos. O resultado abrange todo o período disponível (2008–2025); os valores são nominais, não ajustados pela inflação, e 2025 está incompleto, ressalvas relevantes para interpretar a média agregada.

### GT107 · Corrected · amostra

Quantas internações psiquiátricas resultaram em óbito?

Redação examinada — Quantas internações com especialidade do leito registrada como Psiquiatria resultaram em óbito?

A consulta conta internações (uma linha por AIH) com ESPEC = 5, que no catálogo corresponde a Psiquiatria, e MORTE = true. A redação esclarece o sentido de “psiquiátricas” sem ampliar o construto para outros códigos de saúde mental. O resultado executado é 5.303.

Expectativa na nota original — 1,118 deaths.
Execução da candidata revisada — 1 linha(s). Prévia: [[5303]].

Conferência — A pergunta esclarecida corresponde ao filtro ESPEC = 5 (Psiquiatria, conforme o domínio de internacao.ESPEC) e MORTE = true. COUNT(*) conta internações/AIHs, que é a unidade pedida; não há joins que dupliquem linhas. O total refere-se às internações disponíveis na base (2008–2025; 2025 está incompleto), não a pessoas únicas.

### GT108 · Corrected

Qual a distribuição de internações por raça/cor?

Redação examinada — Quantas internações por raça/cor do paciente?

A consulta preserva as internações sem correspondência na dimensão com LEFT JOIN e as rotula como “Sem informação”, incluindo RACA_COR = 99. Ela agrupa por categoria e não limita os resultados, conforme a distribuição completa solicitada. Porém, as linhas de execução fornecidas somam apenas 168.012.088 internações e omitem categorias: isso é incompatível com o LEFT JOIN e com os totais do catálogo, que abrangem 211.824.495 internações. A consulta não precisa ser substituída; o resultado de execução apresentado deve ser verificado.

Conferência — A pergunta final esclarece que se busca a contagem de internações por raça/cor do paciente, e o SQL corresponde a essa unidade: cada linha de `internacao` é uma AIH única. O `LEFT JOIN` preserva todas as internações, inclusive RACA_COR = 99, ausente da dimensão, e `COALESCE` a apresenta como “Sem informação”. Não há filtros temporais ou outros filtros não pedidos, nem joins que dupliquem linhas. A distribuição é de internações, não de pessoas únicas.

### GT109 · Corrected

Quantas internações foram registradas para pacientes com menos de 1 ano de idade?

Redação examinada — Quantas internações foram de bebês com menos de 1 ano?

A consulta conta linhas da tabela internacao, cuja granularidade é uma AIH por linha. IDADE está em anos completos; portanto, IDADE < 1 identifica pacientes com menos de 1 ano. A redação candidata preserva a intenção original, sem restringi-la apenas a neonatos.

Expectativa na nota original — 861,065.
Execução da candidata revisada — 1 linha(s). Prévia: [[8934410]].

Conferência — A pergunta final preserva a unidade e o critério da original: contar internações de pacientes com menos de 1 ano. No SIHRD9, IDADE está normalizada em anos completos, e menores de 1 ano têm IDADE = 0; portanto, IDADE < 1 seleciona corretamente essas internações. COUNT(*) é adequado porque cada linha de internacao corresponde a uma AIH/internação. O total cobre o período disponível na base (2008–2025) e conta internações, não pessoas únicas.

### GT110 · Corrected · amostra

Qual o total gasto em serviços profissionais nas internações?

Soma monetária reexecutada em centavos (DECIMAL).

Expectativa na nota original — ~R$ 8.12 billion.
Execução da candidata revisada — 1 linha(s). Prévia: [[54555954758.73]].

Conferência — A pergunta pede o total gasto em serviços profissionais nas internações, e a SQL soma VAL_SP diretamente na tabela internacao, cuja unidade é uma AIH/internação; portanto, não há duplicação por joins nem confusão com VAL_TOT ou VAL_UTI. O filtro de NULL não altera a soma: SUM já ignora valores nulos. A base abrange internações com alta entre 2008 e 2025; a consulta não restringe período, em consonância com a pergunta sem recorte temporal. O resultado é R$ 54.555.954.754,70 em valores nominais, sem ajuste por inflação. Internações não equivalem a pessoas únicas, mas a pergunta é sobre gasto nas internações, não sobre indivíduos.

### GT111 · Corrected · amostra

Quantos hospitais registraram internações mas nunca tiveram nenhum óbito registrado?

A consulta conta estabelecimentos CNES com ao menos uma internação e exclui os que têm qualquer internação com MORTE = true. Isso corresponde à intenção original; o resultado informado nas notas não altera a semântica.

Expectativa na nota original — 101 hospitals.
Execução da candidata revisada — 1 linha(s). Prévia: [[1052]].

Conferência — A consulta conta CNES distintos que aparecem em internacao — portanto, hospitais com ao menos uma internação registrada — e exclui cada CNES que tenha qualquer internação com MORTE = true. MORTE é o indicador de óbito durante a internação; NOT EXISTS evita duplicação e a junção por CNES corresponde ao identificador de estabelecimento. O resultado significa «nenhum óbito registrado nas internações desta base, de 2008 a 2025», não ausência de óbitos fora desse período.

### GT112 · Ambiguous

Qual o crescimento percentual anual de internações no estado do RS entre 2008 e 2023, retornando apenas anos com ano anterior disponível?

Redação examinada — Qual foi o crescimento percentual anual das internações de pacientes residentes no estado do RS, por ano de entrada (data de internação), entre 2008 e 2023? Retorne apenas os anos para os quais há contagem do ano anterior.

A consulta original define o período pelo ano de entrada (DT_INTER) e seleciona pacientes residentes no RS (MUNIC_RES); a candidata mudou a data para alta (DT_SAIDA). A redação foi explicitada para fixar essas convenções. A contagem é de AIHs, e LAG compara anos consecutivos disponíveis.

Expectativa na nota original — 15 rows (2009-2023); 2009: +1.43%, 2010: -0.96%, 2011: -1.63%, 2012: +1.77%.
Execução da candidata revisada — 15 linha(s). Prévia: [[2009, 729539, 1.44], [2010, 722677, -0.94], [2011, 710975, -1.62]].

Conferência — A pergunta revisada e o SQL são semanticamente consistentes entre si: ambos medem internações de residentes do RS por ano de entrada (DT_INTER) e calculam a variação percentual em relação ao ano anterior disponível. Porém, divergem da pergunta original, que pede internações «no estado do RS» sem restringir a residência; isso pode significar atendimento realizado no RS, cuja geografia é o município do hospital, não MUNIC_RES. Além disso, o JOIN interno com municipios exclui os códigos de regiões administrativas do DF, embora o recorte de residência no RS torne essa perda irrelevante para esse estado. A saída fornecida também é inconsistente com o SQL: a consulta deveria retornar anos de 2009 a 2023 (15 linhas), mas os resultados mostram apenas cinco linhas, de 2009 a 2013; não é possível validar a saída completa.

### GT113 · Corrected · amostra

Quais são os 10 municípios do RS com taxa de mortalidade acima da média estadual (considerando apenas municípios com mais de 500 internações)?

Redação examinada — Quais são os 10 municípios do RS com taxa de mortalidade acima da média estadual, considerando internações de pacientes residentes em cada município, apenas municípios com mais de 500 internações e todo o período disponível na base? A mortalidade corresponde a óbitos durante a internação.

A consulta candidata usa MUNIC_RES, então mede municípios de residência, mas a pergunta não distinguia residência do local da internação; a redação foi esclarecida. A comparação original usava taxas arredondadas, o que poderia alterar quais municípios ficam acima da média; a consulta corrigida compara as taxas sem arredondamento e arredonda apenas o valor exibido. O agrupamento pelo código municipal evita combinar municípios distintos apenas por nome. A contagem é de AIHs, conforme a granularidade da tabela.

Conferência — A pergunta final preserva o pedido original e esclarece adequadamente a unidade geográfica (residência), o critério de mortalidade (óbito durante a internação), o limite estrito de mais de 500 internações e o período. O SQL é semanticamente coerente: conta internações, calcula a taxa estadual como óbitos sobre todas as internações de residentes no RS e compara cada município com essa taxa agregada; o agrupamento por código evita fundir municípios homônimos. O JOIN com municipios não tem perda de cobertura conhecida para o RS, e não há junções que dupliquem internações. A consulta abrange 2008–2025, como pedido; deve-se apenas interpretar com cautela que o fim de 2025 está incompleto.

### GT114 · Corrected · amostra

Qual a distribuição dos métodos contraceptivos utilizados por pacientes em internações obstétricas, incluindo os casos sem informação?

Redação examinada — Qual a distribuição dos métodos contraceptivos registrados no campo CONTRACEP1 por internação obstétrica (ESPEC = 2), incluindo os casos sem informação?

O SQL corresponde ao filtro de internação obstétrica e preserva registros sem correspondência na dimensão. Porém, conta internações (AIHs), não pacientes distintos, e considera apenas CONTRACEP1; a pergunta foi ajustada para explicitar essa granularidade e esse campo.

Conferência — A pergunta esclarecida pede métodos registrados em CONTRACEP1 por internação obstétrica. ESPEC = 2 identifica internações obstétricas no SIHRD9, e cada linha de internacao corresponde a uma AIH, então COUNT(*) conta internações — não pessoas únicas. O LEFT JOIN preserva registros sem descrição correspondente e COALESCE os inclui em “SEM INFORMACAO”; a junção com contraceptivos é adequada ao campo. O resultado deve ser entendido como distribuição por internação, não por paciente único.

### GT115 · Corrected · amostra

Qual o hospital com maior receita total por especialidade médica, considerando apenas hospitais com mais de 500 internações na especialidade?

Redação examinada — Para cada especialidade do leito registrada na AIH, qual hospital teve a maior receita total nominal de internações, considerando apenas hospitais com mais de 500 internações nessa especialidade? Considere todas as internações disponíveis na base.

Soma monetária reexecutada em centavos (DECIMAL).

Conferência — A reinterpretação como especialidade do leito registrada na AIH é explícita e compatível com a pergunta original, sem confundir ESPEC com especialidade médica da dimensão. A query agrupa internações por ESPEC e CNES, usa COUNT(*) no grão de uma AIH por linha, soma VAL_TOT como receita nominal e aplica estritamente mais de 500 internações antes de escolher o maior total por especialidade. Não há junções que dupliquem linhas nem filtros de período: considera a base disponível, como solicitado. A ressalva é que o fim de 2025 está incompleto; isso limita a cobertura do período, mas não contradiz o pedido de usar todas as internações disponíveis.

### GT116 · Corrected · amostra

Quais são os 10 diagnósticos com maior crescimento absoluto de internações entre os períodos 2008-2012 e 2019-2023, considerando diagnósticos com mais de 1000 internações no primeiro período?

Redação examinada — Quais são os 10 diagnósticos principais com maior crescimento absoluto no número de internações iniciadas nos períodos de 2008–2012 e 2019–2023, considerando apenas diagnósticos com mais de 1.000 internações no primeiro período?

A consulta candidata usa DT_SAIDA, mas a intenção original especifica DT_INTER; a pergunta foi explicitada como internações iniciadas nesses períodos. O LEFT JOIN entre períodos permite comparar também diagnósticos sem ocorrências no segundo período, e a união com cid_manuais evita descrições ausentes para códigos que não constam em cid. A contagem é por linha de internacao, isto é, por AIH.

Conferência — A pergunta final esclarece «iniciadas», e o SQL aplica coerentemente year(DT_INTER) aos dois períodos. Conta internações/AIHs por diagnóstico principal, não pessoas únicas; compara períodos de cinco anos não sobrepostos, exige mais de 1.000 internações no primeiro e ordena pela diferença absoluta entre as contagens. Os joins são à esquerda e os códigos complementares são incluídos, sem filtros adicionais que alterem o escopo pedido.

### GT117 · Invalid

Qual a razão entre internações masculinas e femininas em UTI por ano, considerando apenas internações cirúrgicas (ESPEC = 1)?

Redação examinada — Qual a razão entre internações masculinas e femininas que utilizaram UTI, por ano de entrada (data de internação), considerando apenas internações cirúrgicas (ESPEC = 1)?

A consulta candidata usa o ano de alta (DT_SAIDA), mas a consulta original agrupava pelo ano de entrada (DT_INTER); a pergunta foi esclarecida para preservar essa intenção. O catálogo define MARCA_UTI > 0 como indicador de utilização de UTI, enquanto VAL_UTI > 0 indica valor de UTI faturado e não é equivalente. O fato contém apenas SEXO 1 e 3, e ESPEC = 1 corresponde a leito cirúrgico.

Expectativa na nota original — 16 rows. 2008: homens 11,689 / mulheres 8,181 → razao 142.88%; consistently ~145% across years.
Execução da candidata revisada — 18 linha(s). Prévia: [[2008, 117635, 84574, 1.391], [2009, 131634, 93468, 1.408], [2010, 142066, 101468, 1.4]].

Conferência — A pergunta e o SQL coincidem quanto ao recorte: contam internações (uma AIH por linha), usam MARCA_UTI > 0 para identificar uso de UTI, SEXO = 1/3 para masculino/feminino, ESPEC = 1 para cirúrgicas e agrupam pelo ano de entrada solicitado. A razão é homens divididos por mulheres; não conta pessoas únicas. Porém, o resultado inclui 2025 sem avisar que o fim desse ano está incompleto na base, o que pode tornar a comparação anual enganosa. Também não há perda por joins ou filtros adicionais.

### GT118 · Corrected · amostra

Quais são os 10 hospitais com mais de 1000 internações que nunca registraram nenhuma internação em UTI?

Redação examinada — Entre os hospitais com mais de 1.000 internações e nenhuma internação com uso de UTI, quais são os dez com maior volume de internações?

Especificado o critério de ordenação do top dez.

Conferência — Especificado o critério de ordenação do top dez. Conferidos o SQL e o resultado para a redação final.

### GT119 · Corrected

Qual o custo médio de UTI por especialidade médica e sexo do paciente, considerando apenas internações com custo de UTI registrado?

Redação examinada — Qual o custo médio de UTI por especialidade do leito registrada na AIH e sexo do paciente, considerando apenas internações com valor de UTI registrado?

ESPEC representa a especialidade do leito no padrão da AIH, não uma especialidade médica. A consulta candidata usa os rótulos correspondentes a ESPEC e calcula a média entre internações com VAL_UTI > 0; o fato contém apenas os códigos de sexo 1 e 3. Ajustei a pergunta para explicitar o construto medido.

Conferência — A pergunta final esclarece de forma razoável “especialidade médica” como a especialidade do leito registrada na AIH; o CASE usa o domínio de internacao.ESPEC e não junta incorretamente com a dimensão especialidade. VAL_UTI > 0 seleciona internações com valor de UTI faturado, como pede a pergunta, e AVG(VAL_UTI) calcula o custo médio por internação nesse subconjunto. O agrupamento por ESPEC e SEXO é compatível com o fato: SEXO=1 é masculino e o outro valor presente, 3, é feminino. A consulta usa identificadores válidos e não introduz duplicação por joins.

### GT120 · Invalid

Qual o total e o percentual de internações por doenças respiratórias (CID J%) em cada trimestre do ano no estado do RS?

Redação examinada — Qual o total e o percentual das internações por doenças respiratórias (diagnóstico principal CID-10 iniciado por J) em cada trimestre, entre pacientes residentes no estado do RS? Considere a data de entrada; o percentual de cada trimestre corresponde à sua participação no total anual dessas internações.

A consulta usa MUNIC_RES, portanto define o estado pela residência do paciente, e DT_INTER, a data de entrada. O denominador calcula a participação de cada trimestre no total anual de internações respiratórias, não o percentual de internações respiratórias entre todas as internações de cada trimestre. A redação explicita essas convenções; o SQL candidato corresponde a elas.

Expectativa na nota original — 4 rows.
Execução da candidata revisada — 4 linha(s). Prévia: [[1, 315330, 18.04], [2, 493376, 28.23], [3, 547749, 31.34]].

Conferência — A pergunta especifica a participação de cada trimestre no total anual, mas o SQL agrupa somente por trimestre e calcula o percentual sobre todas as internações do período inteiro, sem separar por ano. Assim, mistura anos e produz percentuais do total acumulado, não percentuais trimestrais de cada ano. A interpretação de RS como residência foi explicitada de forma razoável; o filtro pelo diagnóstico principal iniciado por J e o uso de DT_INTER também correspondem ao escopo declarado.

### GT121 · Corrected · amostra

Quais municípios com mais de 500 internações aparecem simultaneamente no top-20 de volume e no top-20 de taxa de mortalidade nos estados MA e RS?

Redação examinada — Considerando as internações SUS por município de residência, quais municípios dos estados do MA e RS, cada um com mais de 500 internações, aparecem simultaneamente entre os 20 primeiros no volume de internações e na taxa de óbitos durante a internação? Faça as classificações em conjunto para os dois estados; em caso de empate, desempate pelo nome do município e, depois, pela sigla da UF.

O SQL candidato agrupa apenas pelo nome do município, podendo combinar localidades homônimas, e não define como resolver empates nos cortes do top-20. A revisão agrupa pela chave municipal, aplica um desempate explícito e retorna também a UF. A pergunta esclarece que o ranking é conjunto para MA e RS, que a localização é por residência e que a taxa mede óbitos entre internações SUS, não mortalidade populacional.

Expectativa na nota original — 2 municipalities — Bagé and São Leopoldo (RS cities that are both high-volume and high-mortality).
Execução da candidata revisada — 3 linha(s). Prévia: [['Bagé', 'RS'], ['Rio Grande', 'RS'], ['São Leopoldo', 'RS']].

Conferência — A pergunta e o SQL são semanticamente consistentes. A consulta usa município de residência, restringe aos estados MA e RS, aplica o corte de mais de 500 internações antes das classificações e usa internações como unidade de análise. Calcula a taxa como óbitos durante a internação (MORTE) divididos pelo total de internações do município; não confunde isso com causa do óbito. As duas classificações são conjuntas para os municípios elegíveis dos dois estados, com desempate por nome e UF. O join interno com municipios não implica perda conhecida nesses estados: a ressalva de códigos não correspondentes descrita no esquema é específica às regiões administrativas do DF. Não há joins que multipliquem linhas nem filtro temporal adicional incompatível com o pedido.

### GT122 · Corrected

Quais procedimentos, ordenados por volume decrescente, cobrem até 80% do total de atendimentos realizados?

Redação examinada — Quais procedimentos, ordenados por volume decrescente de registros de procedimentos realizados, somam até 80% do total desses registros?

A candidata substituiu a contagem de registros de procedimentos por AIHs distintas, alterando a medida solicitada. Além disso, o INNER JOIN com procedimentos exclui códigos que só constam em procedimentos_manuais. A versão corrigida conta registros da tabela de procedimentos, inclui ambas as dimensões e desempata a ordem por código para tornar o acumulado determinístico.

Conferência — A pergunta final esclarece uma interpretação razoável de “atendimentos realizados” como registros de procedimentos realizados. O SQL conta essas linhas em `internacao_procedimento` (`COUNT(*)`), agrupa por código de procedimento, ordena por volume decrescente e calcula a participação acumulada sobre o total dos registros; portanto, pergunta final e SQL são semanticamente consistentes. Isso não equivale a contar internações ou pessoas únicas: AIHs podem ter linhas repetidas do mesmo procedimento, e o resultado não deve ser interpretado como número de atendimentos únicos. A junção com as tabelas de procedimentos inclui os códigos complementares.

### GT124 · Invalid

Qual a média móvel de 3 anos de internações no estado do RS por ano (2008-2023)?

Redação examinada — Qual foi a média móvel de 3 anos das internações de residentes no estado do RS, agrupadas pelo ano de admissão, de 2008 a 2023?

A candidata usa o ano de alta (DT_SAIDA), mas a consulta original agrupava pelo ano de admissão (DT_INTER); foi restaurada essa escolha. O filtro por MUNIC_RES representa residência no RS, não localização do hospital, e isso foi explicitado na pergunta. A junção com municipios pode excluir registros de regiões administrativas do DF, mas não afeta o recorte de residentes no RS. As primeiras duas médias móveis usam janelas parciais, conforme a janela SQL especificada.

Expectativa na nota original — 16 rows; 2010: 722,515 avg; 2023: ~736k avg (3-year smoothed trend).
Execução da candidata revisada — 16 linha(s). Prévia: [[2008, 719196, 719196.0], [2009, 729539, 724368.0], [2010, 722677, 723804.0]].

Conferência — O recorte por ano de admissão é uma interpretação explicitada pela pergunta reformulada, e a consulta conta internações de residentes no RS. Porém, a janela `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` calcula médias com apenas 1 ou 2 anos nas primeiras linhas; esses valores não são médias de 3 anos.

### GT125 · Unverifiable

Qual a distribuição e percentual de internações em UTI por dia da semana?

Redação examinada — Qual a distribuição e o percentual das internações com valor de UTI registrado, agrupadas pelo dia da semana da internação?

A intenção original usa VAL_UTI > 0, que identifica internações com valor de UTI registrado; MARCA_UTI > 0 mede utilização de UTI e muda o critério. O SQL candidato também agrupava pelo dia da alta, mas o original especifica DT_INTER. A pergunta explicita essas convenções para evitar ambiguidade.

Expectativa na nota original — 7 rows. Weekdays (Mon-Fri) each ~15%, weekends lower (~13%). Mon: 175,763 (15.85%); Fri: 164,461 (14.83%).
Execução da candidata revisada — 7 linha(s). Prévia: [[0, 1695074, 11.38], [1, 2411155, 16.19], [2, 2364389, 15.88]].

### GT126 · Corrected · amostra

Como se distribuem os hospitais em quartis de volume de internações? Mostre o número de hospitais e o intervalo de internações por quartil.

A consulta conta as AIHs de cada CNES na tabela internacao, que tem uma linha por internação, e divide os hospitais em quatro grupos de tamanhos tão próximos quanto possível por volume. Os mínimos e máximos apresentam o intervalo de internações de cada grupo. Os totais e intervalos observados são compatíveis com os 7.071 estabelecimentos do catálogo.

Expectativa na nota original — 4 rows (quartiles). Q1 (lowest): 178 hospitals, 1–3,372 admissions, avg 1,172; Q4 (highest): 177 hospitals, 26,785–584,036 admissions, avg 79,634.
Execução da candidata revisada — 4 linha(s). Prévia: [[1, 1768, 1, 1905, 642.0], [2, 1768, 1905, 9091, 4937.0], [3, 1768, 9092, 30096, 17347.0]].

Conferência — A consulta corresponde à pergunta: conta as internações por CNES na tabela `internacao`, atribui os hospitais a quatro grupos por volume com `NTILE(4)` e informa, para cada grupo, o número de hospitais e os limites mínimo e máximo de internações. A agregação não usa joins que possam duplicar registros. O escopo é o dos hospitais com internações registradas na base, e o volume conta internações/AIHs, não pessoas únicas. Os intervalos podem compartilhar um limite quando há empates, pois `NTILE` pode separar hospitais com o mesmo volume. Os totais abrangem a cobertura disponível (2008–2025), com o fim de 2025 incompleto.

### GT127 · Corrected · amostra

Quais são os 10 diagnósticos com maior queda absoluta de internações entre os períodos 2008-2012 e 2019-2023, considerando diagnósticos com mais de 1000 internações no primeiro período?

Redação examinada — Quais são os 10 diagnósticos principais com maior queda absoluta no número de internações SUS, contando as internações pela data de entrada, entre 2008–2012 e 2019–2023? Considere apenas diagnósticos com mais de 1.000 internações no primeiro período; diagnósticos sem internações no segundo período contam como zero.

A candidata trocou DT_INTER, explicitamente usado na intenção original, por DT_SAIDA, alterando a definição dos períodos; a pergunta final explicita a data de entrada. A junção interna com o segundo período também excluía diagnósticos sem internações nele, embora para a queda absoluta devam ser comparados como zero. A junção à dimensão CID permanece à esquerda para não eliminar diagnósticos ausentes dela; foi acrescentado desempate pelo código do diagnóstico.

Conferência — A pergunta final esclarece razoavelmente a ambiguidade temporal da original: o SQL conta pela data de entrada (DT_INTER), conforme solicitado. DIAG_PRINC corresponde a diagnósticos principais; as contagens são de internações/AIHs, não de pessoas únicas, unidade compatível com a pergunta. As duas janelas têm cinco anos, o filtro n1 > 1000 aplica-se ao primeiro período, e o LEFT JOIN com p2 trata diagnósticos ausentes no segundo como zero sem excluir casos. O LEFT JOIN com cid não elimina códigos sem descrição; isso pode deixar rótulos nulos, mas não altera contagens nem ranking. O resultado descreve diagnósticos principais, não causas de óbito.

### GT128 · Invalid

Quais são os 10 municípios com mais de 1000 internações que têm taxa de internação em UTI mais de duas vezes acima da média nacional?

Redação examinada — Quais são os 10 municípios de residência com mais de 1.000 internações que têm taxa de utilização de UTI mais de duas vezes acima da média nacional?

A pergunta não definia se o município seria o de residência do paciente ou o do hospital; a consulta usa MUNIC_RES, então a redação esclarece essa convenção. O SQL candidato usa MARCA_UTI > 0, que identifica utilização de UTI. VAL_UTI > 0, usado na consulta original, indica valor de UTI faturado e não é a medida adequada de utilização. A contagem é de AIHs; o SQL candidato já corresponde à pergunta revisada.

Expectativa na nota original — 6 municipalities; top: Bagé 13.49%, Cidreira 12.34%, Barra do Ribeiro 12.22%.
Execução da candidata revisada — 10 linha(s). Prévia: [['Lidianópolis', 'PR', 8081, 21.94, 6.98], ['Arapuã', 'PR', 6501, 21.3, 6.98], ['Arapuá', 'MG', 1814, 21.17, 6.98]].

Conferência — A pergunta revisada esclarece razoavelmente que se trata de municípios de residência e de utilização de UTI. O SQL usa corretamente MUNIC_RES, MARCA_UTI > 0, internações como unidade de análise, a taxa nacional ponderada pelo total de internações, o corte de mais de 1.000 e a comparação estrita acima de duas vezes a média. Porém, o INNER JOIN com municipios exclui códigos de regiões administrativas do DF presentes em MUNIC_RES, que não existem nessa dimensão. Isso remove 1.262.450 internações e pode alterar a contagem ou a taxa de localidades elegíveis; portanto, a lista não tem cobertura completa para o escopo consultado.

### GT129 · Corrected · amostra

Quais códigos CID aparecem como diagnóstico principal em óbitos registrados?

Redação examinada — Quais códigos distintos de diagnóstico principal aparecem nas internações com óbito registrado?

Restaurada a abrangência original. A pergunta solicita os códigos presentes, sem restringir a lista aos dez mais frequentes.

Conferência — Restaurada a abrangência original. A pergunta solicita os códigos presentes, sem restringir a lista aos dez mais frequentes. Conferidos o SQL e o resultado para a redação final.

### GT130 · Unverifiable

Quais são os 10 municípios com maior taxa de mortalidade em internações obstétricas, entre aqueles com mais de 200 internações obstétricas e taxa acima da média nacional obstétrica?

Redação examinada — Quais são os 10 municípios de residência com maior taxa de mortalidade entre as internações obstétricas (ESPEC = 2) com alta registrada na base entre 2008 e 2025, considerando apenas municípios identificados na dimensão de municípios, com mais de 200 internações obstétricas e taxa acima da média nacional dessas internações?

A consulta calcula a taxa por internação obstétrica e compara cada município à média nacional, com o limite de volume solicitado. Especifiquei residência, pois o SQL usa MUNIC_RES, e o período por alta, conforme a convenção da base. O JOIN interno à dimensão também exclui códigos de residência sem correspondência nela, incluindo códigos de regiões administrativas do DF; a redação final explicita esse escopo.

Conferência — A pergunta final e o SQL são semanticamente consistentes: contam internações obstétricas (ESPEC = 2), calculam a mortalidade por internação, comparam cada município à média nacional do mesmo conjunto e período, e aplicam os limites pedidos. A escolha de município de residência é uma interpretação razoável e está explicitada; o JOIN também implementa o escopo de municípios identificados na dimensão. Porém, o resultado informado é inconsistente: row_count indica 10, mas rows contém apenas 5 municípios, portanto não é possível validar a lista apresentada como os 10 primeiros. Além disso, 2025 está incompleto na base; a consulta o inclui, então qualquer resultado para 2008–2025 deve ser apresentado com essa ressalva.

### GT131 · Unverifiable

Quais são os 5 procedimentos mais realizados em internações de pacientes indígenas?

Redação examinada — Quais são os 5 procedimentos mais frequentes entre as internações de pacientes indígenas registradas no SIH-RD de 2008 a 2025, contando cada procedimento no máximo uma vez por internação?

O filtro RACA_COR = 5 identifica pacientes indígenas, e contar AIHs distintas evita contabilizar repetidamente o mesmo procedimento em internações longas. A junção candidata apenas com procedimentos exclui códigos presentes somente em procedimentos_manuais; a consulta corrigida inclui ambas as dimensões. A pergunta explicita o período coberto e a unidade de contagem.

Expectativa na nota original — PARTO NORMAL 24,746; TRATAMENTO DE PNEUMONIAS 16,110; PARTO CESARIANO 8,156.
Execução da candidata revisada — 5 linha(s). Prévia: [['PARTO NORMAL', 115069], ['TRATAMENTO DE PNEUMONIAS OU INFLUENZA (GRIPE)', 82266], ['TRATAMENTO DE DOENCAS INFECCIOSAS INTESTINAIS', 40330]].

### GT132 · Corrected · amostra

Quais os 3 hospitais com maior valor médio de serviço hospitalar (VAL_SH) por estado (MA e RS), considerando hospitais com mais de 500 internações?

Redação examinada — Quais são os 3 hospitais com maior valor médio de serviços hospitalares (VAL_SH) por internação em cada um dos estados do Maranhão e do Rio Grande do Sul, considerando hospitais com mais de 500 internações com VAL_SH informado? O estado é o do município onde o estabelecimento está localizado.

A candidata omitiu o filtro VAL_SH IS NOT NULL: embora AVG ignore valores nulos, eles continuariam contando no limite de mais de 500 internações, alterando a população elegível em relação à intenção original. Também classificava pelos valores médios arredondados, o que pode mudar a ordem dos hospitais; a classificação deve usar a média não arredondada. A pergunta explicita que o estado é o do estabelecimento e que o limite considera internações com VAL_SH informado. O agrupamento por CNES preserva a identificação individual do hospital, enquanto o nome é apresentado como rótulo.

Expectativa na nota original — 6 rows.
Execução da candidata revisada — 6 linha(s). Prévia: [['MA', 'CLINICA SAO FRANCISCO', 3872.27], ['MA', 'UTI GRAJAU', 3839.19], ['MA', 'CLINICA LA RAVARDIERE LTDA', 3259.43]].

Conferência — A pergunta final esclarece razoavelmente que o limite de mais de 500 internações se aplica às que têm VAL_SH informado. O SQL filtra essas linhas antes da contagem e da média; agrupa por CNES, calcula a média de VAL_SH e seleciona até três hospitais por estado. A UF vem do município do estabelecimento (hospital.MUNIC_MOV), conforme pedido. A junção com municipios é adequada para MA e RS; a ressalva de cobertura no DF não afeta esses estados. O resultado com apenas dois hospitais no RS é compatível com haver menos de três que atendam ao limite.

### GT133 · Unverifiable

Em qual mês de cada ano (2008-2023) ocorreu o maior número de internações em UTI?

Redação examinada — Em qual(is) mês(es) de cada ano (2008-2023) ocorreu o maior número de internações que utilizaram UTI? Considere a data de internação (entrada).

MARCA_UTI > 0 identifica internações que utilizaram UTI; VAL_UTI > 0 mede valor faturado e não é equivalente ao construto. A contagem é por AIH, a granularidade da tabela. RANK() preserva todos os meses empatados no máximo anual, ao contrário de ROW_NUMBER(), que escolheria apenas um sem critério de desempate. A pergunta explicita a data de entrada, coerente com a candidata.

### GT134 · Invalid

Qual a média de dias de internação por especialidade médica, comparando lado a lado os estados MA e RS?

Redação examinada — Qual é a média de dias de internação por especialidade do leito, conforme a classificação da AIH, comparando lado a lado os estados MA e RS, definidos pela residência do paciente?

A coluna ESPEC representa a especialidade do leito na classificação da AIH, não uma especialidade médica; por isso, a pergunta foi esclarecida para preservar o construto que a consulta mede. A consulta candidata usa os códigos e rótulos correspondentes de ESPEC e compara as médias por estado de residência, sem aplicar um limite mínimo de internações.

Expectativa na nota original — 13 specialties. CLINICOS: MA 4.50 days vs RS 7.06 days; CIRURGICO: MA 4.16 vs RS 4.22; OBSTETRICOS: MA 2.18 vs RS 2.65.
Execução da candidata revisada — 13 linha(s). Prévia: [[1, 'Cirúrgico', 4.15, 4.12], [2, 'Obstétrico', 2.24, 2.66], [3, 'Clínico', 4.67, 7.08]].

Conferência — A pergunta original foi razoavelmente esclarecida como especialidade do leito pela classificação da AIH e geografia por residência; ESPEC e MUNIC_RES atendem a essa interpretação. Porém, o HAVING exige que cada especialidade apareça em ambos os estados e exclui as que existem em apenas um, embora a pergunta peça a comparação por especialidade. Assim, o resultado omite categorias e não representa a comparação completa. O JOIN com municipios não afeta os recortes MA e RS; AVG(DIAS_PERM) calcula a média por internação, não por pessoa única.

### GT135 · Corrected

Quantas internacoes de urgencia foram registradas?

Redação examinada — Quantas internações de urgência foram registradas?

A pergunta corresponde à contagem de internações com CAR_INT = 2, código de urgência no catálogo. O SQL candidato usa a tabela correta e conta cada AIH uma vez; a execução retorna 165.741.036.

Conferência — A pergunta pede a contagem de internações de urgência, e o SQL conta linhas da tabela `internacao`, cuja unidade é uma AIH/internação, filtrando `CAR_INT = 2`, código de urgência. A consulta usa apenas a tabela e coluna adequadas, sem joins que possam duplicar linhas, e não introduz filtros de período ou outros recortes não pedidos. O resultado informado, 165.741.036, corresponde ao total documentado para esse código.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT136 · Corrected

Quantas internacoes eletivas foram registradas?

Redação examinada — Quantas internações eletivas foram registradas?

A pergunta corresponde à contagem de internações com CAR_INT = 1, código de internação eletiva. A tabela internacao tem uma linha por AIH, e a consulta candidata conta essas linhas sem joins que alterem a contagem.

Conferência — A consulta corresponde à pergunta: conta linhas da tabela `internacao`, cuja unidade é uma AIH/internação encerrada, e filtra `CAR_INT = 1`, código de internação eletiva. O valor informado é 44.155.133, consistente com o dicionário. Não há joins que possam duplicar linhas nem denominador adicional ou filtros não pedidos. O resultado conta internações registradas, não pessoas únicas.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT137 · Corrected

Quantas internacoes de alta complexidade foram registradas?

Redação examinada — Quantas internações de alta complexidade foram registradas?

O construto e a contagem por internação estão corretos. No SIHRD9, COMPLEX é numérico e o código 3 representa alta complexidade; a comparação candidata com o texto '03' não corresponde ao tipo/domínio documentado.

Conferência — A pergunta pede a contagem de internações de alta complexidade sem restringir período. `internacao` tem uma linha por AIH/internação, e `COMPLEX = 3` é o código numérico de alta complexidade. Portanto, `COUNT(*)` conta a unidade solicitada no escopo disponível da base; o resultado de 14.664.431 é consistente.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT138 · Corrected

Quantas internacoes tiveram valor total maior que zero?

Redação examinada — Quantas internações tiveram valor total maior que zero?

A consulta candidata conta corretamente AIHs da tabela `internacao` com VAL_TOT positivo, e cada linha representa uma internação. Corrigi apenas a redação para acentuação e a referência à tabela conforme o catálogo; não alterei o construto.

Conferência — A pergunta final preserva o sentido da original. O SQL conta linhas da tabela `internacao`, cuja unidade é uma AIH/internação, e filtra exatamente `VAL_TOT > 0`; não há joins que possam duplicar registros nem filtros de período ou denominadores adicionais. O resultado informado é compatível com essa contagem cadastral no escopo da base SIHRD9.

### GT139 · Corrected · amostra

Quantas internacoes tiveram pneumonia como diagnostico principal?

Redação examinada — Quantas internações tiveram pneumonia como diagnóstico principal, considerando as categorias CID-10 J12 a J18?

A categoria J18 sozinha excluía pneumonias virais e bacterianas identificadas.

Conferência — A categoria J18 sozinha excluía pneumonias virais e bacterianas identificadas. Conferidos o SQL e o resultado para a redação final.

### GT140 · Invalid

Quantas internacoes por COVID ou coronavirus foram registradas?

Redação examinada — Quantas internações tiveram como diagnóstico principal infecção por coronavírus?

A consulta conta AIHs cujo diagnóstico principal é B342 ou B972, códigos de coronavírus indicados na intenção original. Esses códigos, por si só, não identificam especificamente COVID-19; a redação foi ajustada para não sugerir que a contagem seja exclusivamente de casos de COVID-19.

Conferência — A unidade e o campo estão adequados para contar internações por diagnóstico principal: cada linha de `internacao` é uma AIH, e `DIAG_PRINC` é o diagnóstico principal. Porém, o filtro também inclui `B972`, que não foi pedido nem é identificado pelo dicionário como o código a usar para infecção por coronavírus; para COVID/coronavírus nesta base, a orientação é filtrar `DIAG_PRINC = 'B342'`. Assim, o SQL pode incluir diagnósticos além do recorte esclarecido. A contagem é de internações, não de pessoas únicas; sem período especificado, abrange 2008–2025, cujo fim está incompleto.

### GT141 · Unverifiable

Quantas internacoes por diabetes foram registradas?

Redação examinada — Quantas internações encerradas pelo SUS tiveram diabetes mellitus (CID-10 E10 a E14) como diagnóstico principal?

A consulta candidata filtra corretamente os códigos E10–E14 no diagnóstico principal e conta linhas de `internacao`, cada uma correspondente a uma AIH. Ajustei o texto para explicitar que se trata de internações do SUS registradas na base e que diabetes deve ser o diagnóstico principal; a consulta usa o nome real da tabela e mantém o construto pretendido.

### GT142 · Corrected

Quantas internacoes por hipertensao essencial foram registradas?

Redação examinada — Quantas internações do SUS tiveram hipertensão essencial (CID-10 I10) como diagnóstico principal?

A consulta conta AIHs cujo diagnóstico principal começa com I10, compatível com o escopo original. A pergunta foi ajustada para explicitar que se trata do diagnóstico principal, evitando sugerir que o dado identifique qualquer menção à hipertensão durante a internação.

Conferência — A pergunta esclarecida mantém o sentido razoável da original e explicita que hipertensão essencial deve ser identificada pelo diagnóstico principal CID-10 I10. `DIAG_PRINC` é a variável adequada, e `LIKE 'I10%'` seleciona o código sem ponto e eventuais subcódigos da categoria. `COUNT(*)` conta internações, unidade compatível com a pergunta; não implica contar pessoas únicas. A consulta usa a tabela e as colunas válidas e não introduz filtros de período ou outros recortes não solicitados.

### GT143 · Corrected · amostra

Quantas internacoes por acidente vascular cerebral inespecifico foram registradas?

Redação examinada — Quantas internações por acidente vascular cerebral inespecífico foram registradas?

O diagnóstico principal I64 corresponde ao AVC não especificado, e o SQL conta linhas da tabela internacao, cujo grão é uma AIH encerrada. O filtro por prefixo I64 não altera indevidamente esse construto.

Conferência — A pergunta pede a contagem de internações cujo diagnóstico principal é AVC inespecífico. DIAG_PRINC é o diagnóstico principal por AIH, e I64 é o código CID-10 correspondente; o filtro por prefixo também inclui eventuais subcódigos. COUNT(*) conta linhas de internacao, cuja unidade é uma AIH/internação, não pessoas únicas. A consulta usa apenas a tabela adequada, sem joins que possam duplicar ou excluir registros, sem denominador ou recorte temporal não solicitado. O total informado é 2.703.251 internações no período coberto pela base.

### GT144 · Corrected · amostra

Quantas internacoes por infarto agudo do miocardio foram registradas?

Redação examinada — Quantas internações tiveram infarto agudo do miocárdio, categoria CID-10 I21, como diagnóstico principal?

Explicitado o recorte de infarto agudo sem incluir infarto subsequente I22.

Conferência — Explicitado o recorte de infarto agudo sem incluir infarto subsequente I22. Conferidos o SQL e o resultado para a redação final.

### GT145 · Corrected

Quantas internacoes de pacientes indigenas foram registradas?

Redação examinada — Quantas internações de pacientes indígenas foram registradas?

A consulta conta as internações (uma linha por AIH) com RACA_COR = 5, correspondente à categoria Indígena. A tabela `internacao` e o filtro estão corretos.

Conferência — A pergunta e o SQL são semanticamente consistentes para contar internações registradas de pacientes classificados como indígenas: RACA_COR = 5 corresponde a Indígena, e cada linha de internacao representa uma AIH/internação, sem joins que possam duplicar registros. Portanto, o resultado é 588.244 internações — não pessoas únicas. A consulta não impõe recorte temporal nem exclui registros adicionais; usa a contagem cadastral conforme o escopo amplo da pergunta.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT146 · Unverifiable

Quantas internacoes de pacientes pardos foram registradas?

Redação examinada — Quantas internações de pacientes pardos foram registradas?

A intenção e o filtro estão corretos: RACA_COR = 3 identifica pacientes pardos, e cada linha de internacao representa uma AIH. A SQL candidata usa a tabela correta, mas substitui-se para remover aspas desnecessárias; o nome correto da tabela é internacao.  elided

### GT147 · Corrected

Quantas internacoes estao com raca/cor sem informacao?

Redação examinada — Quantas internações estão com raça/cor sem informação?

A consulta conta linhas de internacao com RACA_COR = 99, que o catálogo identifica como “Sem informação”. Como cada linha corresponde a uma AIH, a contagem mede o total de internações solicitado.

Conferência — A pergunta pede a contagem de internações com raça/cor sem informação. No SIHRD9, RACA_COR = 99 representa exatamente essa categoria; COUNT(*) na tabela internacao conta internações, sem duplicação por joins. O resultado informado, 48.509.476, corresponde à contagem registrada no dicionário semântico.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT148 · Corrected

Quantas internacoes tiveram custo de UTI maior que zero?

Redação examinada — Quantas internações tiveram custo de UTI maior que zero?

A pergunta original e a candidata preservam o mesmo construto: contar AIHs com VAL_UTI positivo. A tabela internacao tem uma linha por AIH, então COUNT(*) não multiplica internações; a execução retorna 14.890.642. A troca do nome da tabela para internacao corresponde ao catálogo.

Conferência — A pergunta pede internações com custo de UTI maior que zero, e o SQL conta linhas de internacao em que VAL_UTI > 0. Como cada linha é uma AIH/internação e N_AIH é único, COUNT(*) não duplica unidades; não há joins, filtros adicionais nem problema de denominador ou período. VAL_UTI é a variável correta para valor de UTI faturado — distinta de MARCA_UTI, que indicaria uso de UTI. O resultado de 14.890.642 corresponde à contagem descrita.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT149 · Corrected · amostra

Quantas internacoes tiveram permanencia registrada como zero dias?

Redação examinada — Quantas internações tiveram permanência registrada como zero dias?

A consulta conta as linhas de internacao com DIAS_PERM igual a zero. Cada linha representa uma AIH, e a redação corresponde a essa contagem.

Conferência — A pergunta e a consulta são semanticamente equivalentes: contam linhas da tabela `internacao` com `DIAS_PERM = 0`, isto é, AIHs/internações cuja permanência registrada é zero dias. A tabela tem uma linha por AIH e `N_AIH` é único, portanto `COUNT(*)` não duplica internações. Não há joins que possam alterar a contagem, nem filtros adicionais ou restrição temporal não solicitada. O resultado informado, 14.336.465, responde à pergunta no escopo da base SIHRD9.

### GT150 · Corrected · amostra

Quantas internacoes tiveram permanencia de pelo menos 15 dias?

Redação examinada — Quantas internações tiveram permanência de pelo menos 15 dias?

A consulta conta cada linha de internacao, correspondente a uma AIH, e filtra corretamente DIAS_PERM >= 15. A redação preserva a intenção original.

Conferência — A pergunta original e a pergunta final são semanticamente equivalentes. O SQL conta linhas da tabela internacao, cuja granularidade é uma AIH/internação única, e aplica exatamente o critério de permanência de pelo menos 15 dias (`DIAS_PERM >= 15`). Não há joins que possam duplicar registros nem filtros adicionais que alterem o escopo. O resultado é uma contagem de internações, não de pessoas únicas, como a pergunta solicita.

### GT151 · Corrected · amostra

Qual a mediana da idade dos pacientes internados?

Redação examinada — Qual é a mediana da idade registrada nas internações do SUS?

A consulta usa a tabela correta (`internacao`) e `IDADE`, que o catálogo define como idade em anos completos. Como cada linha representa uma AIH e não há identificador para deduplicar pacientes, a pergunta foi ajustada para explicitar que a mediana se refere às internações, não a pacientes únicos.

Conferência — A pergunta final preserva o sentido da original: ambas pedem a mediana da idade dos pacientes nas internações. O SQL usa a tabela correta, e IDADE está normalizada em anos completos, portanto a mediana 37,0 é expressa em anos. A unidade de análise é a internação (AIH), não pessoas únicas; a formulação final, ao falar de idade registrada nas internações, é compatível com esse escopo. IDADE não é nula segundo o esquema, então o filtro não exclui registros na prática. Não há joins, denominador, período ou filtros adicionais que alterem materialmente o escopo pedido.

### GT152 · Corrected · amostra

Qual a mediana do valor total das internacoes com valor informado?

Redação examinada — Qual a mediana do valor total das internações com valor informado?

A consulta calcula a mediana de VAL_TOT para internações em que o campo não é nulo, conforme o escopo da pergunta. A tabela internacao é a tabela correta do catálogo.

Conferência — A pergunta pede a mediana do valor total das internações com valor informado. A consulta calcula MEDIAN(VAL_TOT) na tabela internacao, cuja unidade é uma internação (AIH), e exclui valores NULL, correspondendo à interpretação razoável de “informado”. Não há joins que possam duplicar internações nem filtros adicionais; o resultado abrange o período disponível na base, de 2008 a 2025.

### GT153 · Corrected

Quantas internacoes possuem CID de morte preenchido?

Redação examinada — Quantas internações possuem CID de morte preenchido?

Ajustei a tabela para o nome correto no SIHRD9 (`internacao`) e o filtro para excluir os placeholders documentados: vazio até 2014 e '0000' a partir de 2015. Assim, a consulta conta os 2.843.719 registros com CID de morte real; comparar apenas com '0' não identifica esses placeholders.

Conferência — A consulta conta internações com CID_MORTE diferente dos placeholders '' e '0000', conforme a codificação da base, e retorna 2.843.719. Esse campo tem cobertura real apenas de 2008 a 2014; portanto, o resultado é a contagem de registros preenchidos nesse período, não uma contagem completa de toda a série histórica.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT154 · Corrected · amostra

Quantas internacoes ocorreram no mes de janeiro?

Redação examinada — Quantas internações ocorreram no mês de janeiro? Considere a data de internação (entrada).

A redação esclarece que o recorte usa a data de entrada, como na intenção original. O SQL conta as internações cuja DT_INTER cai em janeiro e não introduz filtros ou junções que alterem a contagem.

Conferência — A pergunta esclarece que o recorte deve usar a data de entrada, e o SQL filtra corretamente o mês de janeiro em DT_INTER. COUNT(*) conta internações (uma linha por AIH, com N_AIH único), não pessoas únicas. Como não foi especificado um ano, a consulta soma as internações de todos os janeiros disponíveis na base, de 2008 a 2025.

### GT155 · Corrected

Quantas internacoes ocorreram no primeiro trimestre?

Redação examinada — Quantas internações ocorreram no primeiro trimestre? Considere a data de internação (entrada).

A consulta conta linhas da tabela de internações, cujo grão é uma AIH, e filtra corretamente as entradas ocorridas no primeiro trimestre. O esclarecimento da pergunta corresponde à intenção original.

Conferência — A pergunta esclarecida especifica corretamente a data de entrada, e EXTRACT(QUARTER FROM DT_INTER) = 1 seleciona internações iniciadas em janeiro, fevereiro ou março. COUNT(*) conta AIHs, isto é, internações — não pessoas únicas — sem joins que dupliquem linhas. Como não há filtro de ano, o resultado agrega o primeiro trimestre de todos os anos disponíveis na base (2008–2025); essa é uma interpretação razoável do pedido.

### GT156 · Corrected · amostra

Quantas internacoes foram de pacientes com 80 anos ou mais?

Redação examinada — Quantas internações foram de pacientes com 80 anos ou mais?

A consulta conta linhas da tabela internacao, cujo grão é uma AIH, e filtra IDADE >= 80. O catálogo confirma que IDADE está em anos completos; portanto, o filtro corresponde à intenção original.

Conferência — A pergunta final preserva o sentido da original. O SQL conta linhas da tabela `internacao`, cuja unidade é uma AIH/internação, e filtra `IDADE >= 80`; no SIHRD9, `IDADE` já está normalizada em anos completos, então o corte corresponde a pacientes com 80 anos ou mais. Não há joins que possam duplicar registros nem filtros temporais ou de cobertura não pedidos. O resultado é uma contagem de internações, não de pessoas únicas, coerente com a unidade solicitada.

### GT157 · Corrected · amostra

Quantas internacoes foram de criancas de 1 a 4 anos?

Redação examinada — Quantas internações foram de crianças de 1 a 4 anos?

A consulta conta linhas de internacao, cada uma correspondente a uma AIH, e filtra IDADE entre 1 e 4 anos. O catálogo confirma que IDADE está expressa em anos completos; o nome correto da tabela no SIHRD9 é internacao.

Conferência — A pergunta e o SQL são semanticamente consistentes: contam linhas de internacao, cuja unidade é uma AIH/internação, e IDADE está normalizada em anos completos. BETWEEN 1 AND 4 inclui corretamente crianças com 1, 2, 3 ou 4 anos. COUNT(*) é adequado para contar internações, não pessoas únicas. Não há joins, filtros adicionais nem denominador ou recorte temporal implícito; o resultado abrange toda a cobertura disponível na base, de 2008 a 2025, por data de alta.

### GT158 · Corrected

Quantas internacoes de pacientes com idade zero resultaram em morte?

Redação examinada — Quantas internações de pacientes com idade zero resultaram em morte?

A consulta conta registros de internação com IDADE = 0 e MORTE = true. O catálogo define IDADE em anos completos, sendo zero para menores de um ano; MORTE indica óbito durante a internação. A tabela e os campos usados correspondem ao catálogo.

Conferência — A pergunta e o SQL são semanticamente consistentes: a unidade contada é a internação/AIH, não pessoas únicas; `IDADE = 0` significa idade em anos completos, incluindo menores de 1 ano, e `MORTE = true` indica óbito durante a internação. `COUNT(*)` é apropriado no grão de uma linha por AIH e não há joins que possam duplicar registros, nem filtros temporais ou de cobertura adicionais. O resultado é 307.112 internações com essas condições.

### GT159 · Corrected · amostra

Quantas internacoes estao com valor total nulo?

Redação examinada — Quantas internações estão com valor total nulo?

A consulta conta diretamente as internações com VAL_TOT nulo na tabela internacao, preservando a intenção original. O resultado é 0.

Conferência — A pergunta pede a contagem de internações cujo VAL_TOT é nulo. O SQL consulta a tabela correta, aplica exatamente esse filtro e COUNT(*) conta linhas de internação; como cada linha representa uma AIH única, não há duplicação por joins nem problema de unidade. Não acrescenta filtros de período ou de população que alterem o escopo. O resultado informado, 0, corresponde à ausência de valores nulos.

### GT160 · Corrected · amostra

Quantas internacoes tem data de entrada fora do periodo de 2007 a 2023?

Redação examinada — Quantas internações têm data de entrada fora do período de 2007 a 2023?

A consulta conta AIHs cuja data de entrada é anterior a 2007 ou posterior a 2023, sem alterar a intenção original. A base cobre entradas de 2008 a 2025, portanto o resultado corresponde às internações de 2024 e 2025.

Conferência — A pergunta pede internações cuja data de entrada está fora do intervalo de 2007 a 2023; o SQL usa corretamente DT_INTER e considera fora as datas anteriores a 2007-01-01 ou posteriores a 2023-12-31, tratando os anos-limite como inclusivos. COUNT(*) conta internações porque cada linha de internacao corresponde a uma AIH única. O escopo temporal disponível começa em 2008, então não há registros anteriores a 2007 na base; isso não invalida a contagem das internações fora do intervalo observado.

### GT161 · Corrected · amostra

Quantos hospitais cadastrados existem no MA e no RS?

Redação examinada — Quantos hospitais cadastrados estão localizados no Maranhão (MA) e no Rio Grande do Sul (RS), segundo o município do estabelecimento?

A consulta conta corretamente os estabelecimentos por UF usando o município do hospital. A pergunta foi esclarecida para indicar que se trata da localização do estabelecimento.

Conferência — A pergunta esclarecida define a localização pelo município do estabelecimento, e o SQL implementa isso usando `hospital.MUNIC_MOV` ligado à chave correta `municipios.CO_MUNICIPIO_6D`, filtrando MA e RS e contando os hospitais cadastrados por UF. A junção não duplica os registros: cada hospital corresponde a um estabelecimento e a chave municipal identifica um município. A limitação de cobertura documentada para municípios ausentes refere-se a regiões administrativas do DF, não afeta MA nem RS. Os resultados reportados são, portanto, consistentes com o escopo definido.

### GT162 · Corrected

Quantos municipios possuem latitude e longitude cadastradas?

Redação examinada — Quantos municípios possuem latitude e longitude cadastradas?

A consulta conta os municípios com ambas as coordenadas não nulas, conforme a intenção original e as colunas disponíveis no catálogo. A execução retorna 5.570, sem necessidade de alteração.

Conferência — A consulta conta as linhas da dimensão `municipios` em que latitude e longitude estão ambas preenchidas, correspondendo diretamente à pergunta sobre municípios com as duas coordenadas cadastradas. A unidade de análise é o município na dimensão, e não há joins ou filtros adicionais que alterem o escopo.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT163 · Corrected

Quantos registros socioeconomicos possuem populacao informada?

Redação examinada — Quantos registros socioeconômicos possuem população informada?

A pergunta e a consulta preservam o mesmo construto: contar registros da tabela socioeconomico com QT_POPULACAO não nulo. A consulta candidata é equivalente à original; a execução retorna 77.965 registros.

Conferência — A pergunta pede a contagem de registros socioeconômicos com população informada, e o SQL conta exatamente as linhas de `socioeconomico` em que `QT_POPULACAO` não é NULL. A tabela tem 77.965 registros e o resultado informado conta esse escopo cadastral, sem filtros ou joins que alterem a contagem.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT164 · Corrected · amostra

Qual a populacao total registrada nos indicadores socioeconomicos de 2021?

Redação examinada — Qual a população total registrada nos indicadores socioeconômicos de 2021?

A tabela socioeconomico tem uma linha por município e ano, e QT_POPULACAO é o indicador de população. Somar esse campo para NU_ANO = 2021 corresponde à intenção original; a consulta candidata está correta.

Conferência — A consulta corresponde à população total registrada nos indicadores socioeconômicos de 2021: soma QT_POPULACAO na tabela socioeconomico, filtrada por NU_ANO = 2021. A tabela tem uma linha por município e ano, portanto a soma não duplica municípios por junção.

### GT165 · Corrected · amostra

Qual o maior PIB per capita registrado na tabela socioeconomica?

A consulta calcula o máximo de VL_PIB_PERCAPITA; MAX ignora valores NULL, correspondendo ao escopo da pergunta. O catálogo não informa limites de plausibilidade para esse indicador.

Conferência — A pergunta pede o maior valor registrado na própria tabela socioeconomico, e MAX(VL_PIB_PERCAPITA) retorna exatamente esse máximo. A consulta usa a tabela e a coluna corretas, sem joins que possam duplicar registros nem filtros ou denominadores não solicitados. O resultado é o máximo cadastrado, sem interpretação adicional.

### GT166 · Corrected · amostra

Quantos registros de procedimento estao sem codigo de procedimento realizado?

Redação examinada — Quantos registros de procedimento estão sem código de procedimento realizado?

A redação candidata mudou a intenção original: contou códigos sem correspondência na tabela procedimentos, não registros com PROC_REA nulo. Além disso, há códigos válidos presentes apenas em procedimentos_manuais, então ausência em procedimentos não significa ausência de código.

Conferência — A pergunta pede a contagem de registros na tabela de procedimentos sem código realizado. O SQL consulta a tabela adequada e conta as linhas cujo PROC_REA é NULL; esse critério corresponde a “sem código” e não há necessidade de joins ou denominador adicional. O resultado 0 é coerente com o esquema, que descreve PROC_REA como código presente nas linhas da tabela.

### GT167 · Corrected

Quantas internacoes possuem ocupacao CBOR informada?

Redação examinada — Quantas internações possuem ocupação CBOR informada?

A consulta conta AIHs, que é a granularidade de internacao. No SIHRD9, CBOR nunca é NULL; '000000' representa ocupação não informada. Portanto, o filtro CBOR <> '000000' mede corretamente o construto.

Conferência — A pergunta original e a pergunta final são semanticamente equivalentes. O SQL conta linhas de `internacao`, cuja unidade é uma AIH/internação; portanto não afirma contar pessoas únicas. `CBOR <> '000000'` identifica ocupação informada conforme o dicionário (CBOR não é NULL e '000000' é o código de não informado). Não há joins, duplicação, denominador ou filtro temporal adicional. O resultado informado, 22.168 internações, é coerente com o escopo cadastral solicitado.

Exclusão do sorteio — Valor escalar já exposto no catálogo disponibilizado ao modelo.

### GT168 · Corrected · amostra

Qual a distribuicao de internacoes por sexo?

Redação examinada — Qual a distribuição de internações por sexo, em número e percentual do total?

A consulta candidata conta corretamente as internações por sexo: os códigos presentes no fato (1 e 3) correspondem a uma linha cada na dimensão, sem multiplicar internações. Porém, omite o percentual da distribuição, parte da intenção original; a consulta foi ajustada para incluí-lo.

Conferência — A pergunta final apenas explicita que a distribuição deve incluir contagens e percentual do total, mantendo o sentido da pergunta original. O SQL é semanticamente adequado: conta internações, que é a unidade disponível no SIH-RD, e não pessoas únicas; a junção com `sexo` não duplica registros e consolida corretamente os códigos femininos 2 e 3, embora o fato use apenas 3, e o masculino 1. O percentual usa como denominador todas as internações representadas pela junção, sem filtros adicionais, e os resultados somam 100%. O escopo temporal é toda a cobertura da base (2008–2025); não há perda de cobertura por período nem filtro não solicitado.

### GT169 · Unverifiable

Qual a distribuicao das internacoes por carater de atendimento?

Redação examinada — Qual é a distribuição das internações do SUS por caráter de atendimento, incluindo categorias sem descrição disponível na dimensão?

A consulta candidata usa INNER JOIN, que pode excluir internações sem correspondência na dimensão e, portanto, não garantir a distribuição da população completa. O LEFT JOIN preserva todas as internações; agrupar também pelo código mantém distintas categorias que eventualmente não tenham descrição. A redação foi ajustada para explicitar esse escopo.

Conferência — A pergunta reformulada preserva o sentido da original e o SQL é semanticamente adequado: cada linha de `internacao` representa uma AIH, `COUNT(*)` conta internações, e o `LEFT JOIN` mantém categorias sem correspondência na dimensão. Porém, a saída informada declara `row_count: 6`, mas apresenta apenas cinco linhas; assim, não é possível verificar a distribuição completa nem confirmar a categoria ausente.

### GT170 · Corrected

Qual a quantidade de internacoes por complexidade assistencial?

Redação examinada — Qual a quantidade de internações do SUS por complexidade assistencial registrada, incluindo os registros sem classificação?

A tabela fato é `internacao`, e cada linha representa uma AIH. O INNER JOIN candidato exclui 12 internações com COMPLEX = 0, código sem rótulo na dimensão. O LEFT JOIN mantém esses registros e os identifica como “Sem classificação”, sem alterar a contagem das demais complexidades.

Conferência — A pergunta final preserva o sentido da original e esclarece razoavelmente que se contam internações por complexidade registrada, incluindo os 12 registros sem classificação. No SIHRD9, cada linha de `internacao` representa uma AIH/internação, e `N_AIH` é único; portanto, `COUNT(*)` mede internações, não pessoas. O `LEFT JOIN` pela chave numérica correta (`COMPLEX`) não multiplica linhas e mantém os códigos sem correspondência na dimensão, rotulados como sem classificação. Os resultados — 197.160.052 de média, 14.664.431 de alta e 12 sem classificação — correspondem aos valores documentados. A consulta não acrescenta recortes de período, filtros clínicos ou denominadores não pedidos.

### GT171 · Corrected · amostra

Qual a taxa de mortalidade por complexidade assistencial?

Redação examinada — Qual foi a taxa de mortalidade hospitalar entre as internações do SUS, por complexidade assistencial registrada?

A consulta candidata calcula corretamente a proporção de óbitos durante a internação, mas o INNER JOIN exclui 12 registros com COMPLEX = 0, código ausente da dimensão. O LEFT JOIN preserva essas internações e as identifica como não classificadas.

Conferência — A pergunta refinada preserva o sentido da original e especifica a unidade como internações do SUS por complexidade registrada. O SQL é semanticamente adequado: conta linhas de internacao, cuja granularidade é uma AIH/internação, classifica pela complexidade numérica com a dimensão correspondente e calcula mortes hospitalares (MORTE) como porcentagem do total de internações em cada grupo. O LEFT JOIN mantém os 12 registros sem classificação, sem perda de cobertura; os denominadores e numeradores apresentados são coerentes com os totais do schema. Não há duplicação nos joins, pois a chave da dimensão complexidade corresponde às categorias registradas. O resultado descreve internações, não pessoas únicas, e mortalidade hospitalar, não causa do óbito.

### GT172 · Unverifiable

Quais sao os 10 municipios de residencia com maior numero de obitos hospitalares?

Redação examinada — Quais são os 10 municípios de residência com maior número de óbitos hospitalares? Considere as regiões administrativas do Distrito Federal como parte de Brasília.

A consulta candidata agrega os códigos 5300xx das regiões administrativas do DF a Brasília, o que evita excluir essas internações e corresponde à dimensão, que só contém Brasília para o DF. A pergunta foi esclarecida para explicitar essa convenção. A contagem mede AIHs com óbito, agrupadas pelo município de residência.

### GT173 · Corrected

Quais sao os 10 CIDs de infarto agudo do miocardio mais frequentes nas internacoes?

Redação examinada — Quais são os 10 CIDs de infarto agudo do miocárdio mais frequentes nas internações?

A consulta conta internações por código de diagnóstico principal iniciado por I21, sem multiplicação de linhas. Embora peça até 10, os dados retornam apenas quatro CIDs correspondentes; o limite não altera a métrica.

Conferência — A consulta identifica os códigos CID-10 da categoria I21 (infarto agudo do miocárdio) pelo diagnóstico principal e conta internações: cada linha de `internacao` é uma AIH única, e a junção com `cid` não multiplica linhas. Considerar apenas o diagnóstico principal é um recorte razoável para a pergunta; nesse recorte, retornar 7 códigos, embora se peça até 10, é válido se só 7 estiverem presentes. Não abrange infarto registrado apenas como diagnóstico secundário.

### GT174 · Corrected · amostra

Quais capitulos CID aparecem com maior volume de internacoes?

Redação examinada — Quais são os dez capítulos CID-10 do diagnóstico principal com maior número de internações?

O SQL ranqueia os dez primeiros capítulos pelo diagnóstico principal.

Conferência — O SQL ranqueia os dez primeiros capítulos pelo diagnóstico principal. Conferidos o SQL e o resultado para a redação final.

### GT175 · Corrected

Qual a taxa de mortalidade por sexo?

Redação examinada — Qual a taxa de mortalidade hospitalar por sexo?

A consulta calcula, para cada sexo, a proporção de internações com MORTE = true entre as internações daquele sexo. A junção com sexo classifica corretamente os códigos presentes no fato (1 = masculino; 3 = feminino), e não há multiplicação de linhas.

Conferência — A pergunta final esclarece razoavelmente que se trata de mortalidade hospitalar. O SQL calcula, por sexo, internações com MORTE dividido por todas as internações daquele sexo, multiplicado por 100; essa é a taxa por internação, não por pessoa única. O join com sexo não duplica nem exclui registros: os códigos do fato (1 e 3) têm correspondência única, masculina e feminina, respectivamente. Não há filtros ou joins adicionais que alterem a cobertura. O resultado abrange as internações disponíveis de 2008 a 2025; os últimos meses de 2025 estão incompletos.

### GT176 · Ambiguous

Qual a idade media dos pacientes por sexo?

Redação examinada — Qual a idade média dos pacientes por sexo?

A consulta calcula a média de IDADE, que o catálogo confirma estar em anos completos, agrupada por sexo. Os códigos presentes no fato (1 e 3) correspondem a masculino e feminino; o código 2 também rotulado como feminino não está presente no fato. A junção não altera a granularidade das internações.

Conferência — O SQL calcula a idade média por internação (cada AIH), não por pessoa única: o SIHRD9 não permite identificar pacientes únicos, e uma pessoa pode ter várias internações. O sexo está corretamente associado à dimensão e IDADE já está expressa em anos, mas não se pode afirmar que o resultado responda à média por paciente sem esclarecer que a unidade pretendida são as internações.

### GT177 · Corrected · amostra

Qual o custo medio de internacao por sexo?

A consulta calcula a média de VAL_TOT por sexo entre as internações com valor total informado. A junção pelo código de sexo é adequada e não altera a granularidade das AIHs.

Conferência — A pergunta pede custo médio da internação por sexo, e o SQL calcula AVG(VAL_TOT) agrupado pelo rótulo da dimensão sexo. No fato, SEXO só assume 1 (masculino) e 3 (feminino); ambos fazem join corretamente, sem duplicação, e o código 2 da dimensão não acrescenta linhas. A unidade é a internação faturada, não pessoas únicas. O período abrange toda a base SIHRD9, conforme a pergunta sem recorte temporal explícito.

### GT178 · Corrected · amostra

Qual a distribuicao percentual de internacoes por raca/cor, excluindo sem informacao?

Redação examinada — Qual a distribuição percentual das internações por raça/cor, excluindo as sem informação?

A consulta candidata retorna apenas quatro categorias, embora o catálogo registre internações indígenas (RACA_COR = 5). O INNER JOIN está excluindo essa categoria; agrupar os códigos válidos e rotulá-los conforme o catálogo preserva a população solicitada, excluindo apenas sem informação.

Conferência — A consulta corresponde à pergunta: conta internações (não pessoas únicas), inclui apenas os códigos de raça/cor 1–5 e calcula cada percentual sobre o total dessas internações, excluindo corretamente RACA_COR = 99 (“sem informação”). Os rótulos dos códigos também estão corretos. O resultado cobre as altas de 2008–2025; 2025 está incompleto, e a proporção sem informação varia bastante ao longo do tempo. Isso limita interpretações temporais, mas não torna incorreta a distribuição agregada solicitada.

### GT179 · Corrected · amostra

Qual a taxa de mortalidade por raca/cor identificada?

Redação examinada — Qual a taxa de mortalidade por raça/cor identificada?

A junção e a agregação calculam a proporção de internações com óbito em cada raça/cor presente na dimensão. Assim, registros sem informação de raça/cor (código 99, ausente da dimensão) ficam excluídos, conforme pede a pergunta.

Conferência — A consulta calcula corretamente a taxa de óbitos durante a internação (MORTE) por raça/cor, usando a média do indicador multiplicada por 100. O JOIN interno restringe o cálculo às categorias identificadas 1–5, conforme a interpretação razoável de “raça/cor identificada”; a categoria 99, sem informação, fica fora. A unidade é internação (AIH), não pessoas únicas. O período é toda a base disponível, 2008–2025; os meses finais de 2025 estão incompletos, e a cobertura do preenchimento de raça/cor varia bastante ao longo do tempo.

### GT180 · Corrected · amostra

Qual o total de internacoes por mes em 2023?

Redação examinada — Qual o total de internações por mês em 2023? Considere a data de internação (entrada).

A pergunta mantém a intenção original de agrupar as internações de 2023 pelo mês de entrada. O SQL conta linhas de internacao, cuja granularidade é uma AIH, e filtra e agrupa corretamente por DT_INTER.

Conferência — A pergunta final preserva o pedido original e esclarece que o agrupamento deve usar a data de entrada. O SQL usa DT_INTER para filtrar 2023 e agrupar por mês; COUNT(*) conta internações, pois cada linha de internacao corresponde a uma AIH única. Não há joins que possam duplicar registros nem filtros adicionais não solicitados.

### GT181 · Ambiguous

Qual a evolucao anual das internacoes por doencas respiratorias?

Redação examinada — Qual foi a evolução anual das internações por doenças respiratórias, agrupadas pelo ano de entrada (data de internação)?

A candidata agrupava pela data de saída, mas a consulta original define a série pelo ano de entrada (DT_INTER). A pergunta explicita essa convenção, e o SQL usa a tabela e o campo corretos do SIHRD9.

Conferência — O SQL mede internações cujo diagnóstico principal pertence ao capítulo J da CID-10, uma interpretação plausível de “doenças respiratórias”, e usa corretamente o ano de entrada conforme o esclarecimento. Porém, a base codifica COVID-19 principalmente como B342, fora do capítulo J; assim, a série não inclui essas internações e pode representar de forma materialmente incompleta a evolução respiratória, sobretudo nos anos da pandemia. Além disso, 2025 está incompleto. Conta internações, não pessoas únicas.

### GT182 · Invalid

Qual a evolucao anual de internacoes e mortes por COVID ou coronavirus?

Redação examinada — Qual foi a evolução anual, por ano de internação (entrada), do número de internações por coronavírus e das mortes durante essas internações, considerando os códigos B342 e B972?

A candidata agrupa pelo ano de alta (DT_SAIDA), mas a intenção original e a consulta de referência usam o ano de entrada (DT_INTER). A pergunta explicita essa convenção. Também ajustei o nome da tabela para internacao, conforme o catálogo.

Conferência — A consulta corresponde à interpretação explicitada: conta AIHs cujo diagnóstico principal é B342 ou B972, agrupa pelo ano de entrada solicitado e conta MORTE como óbito ocorrido durante a internação; não há joins que dupliquem linhas. Porém, inclui 2025 sem alertar que o fim do ano está incompleto, o que pode distorcer a evolução anual. Os totais são internações, não pessoas únicas, e esses códigos não comprovam COVID por teste; B342 é a codificação prática de infecção por coronavírus não especificada.

### GT183 · Corrected · amostra

Qual a evolucao anual das internacoes com uso de UTI?

Redação examinada — Qual foi a evolução anual das internações com uso de UTI, agrupadas pelo ano de admissão?

A intenção original define a série pelo ano de admissão (DT_INTER), mas a SQL candidata agrupa pelo ano de alta (DT_SAIDA), o que pode atribuir uma internação a outro ano. A pergunta explicita a convenção temporal. MARCA_UTI > 0 identifica uso de UTI; a contagem é de internações/AIHs.

Conferência — A pergunta final esclarece que o agrupamento anual deve usar o ano de admissão, e `year(DT_INTER)` implementa exatamente esse recorte. `MARCA_UTI > 0` identifica uso de UTI; cada linha de `internacao` corresponde a uma internação, sem joins que possam duplicar contagens. A série inclui 2025, cujo período final está incompleto, então seus valores não devem ser interpretados como uma queda ou tendência anual sem ressalva.

### GT184 · Invalid

Qual a permanencia media por ano de internacao?

Redação examinada — Qual foi a permanência média, em dias, por ano de entrada (internação)?

A intenção original é agrupar pelo ano de entrada, DT_INTER. A consulta candidata usa DT_SAIDA, que agrupa pelo ano da alta e altera o construto temporal solicitado. A tabela correta no SIHRD9 é internacao.

Conferência — A média de DIAS_PERM agrupada por year(DT_INTER) corresponde à interpretação esclarecida de ano de entrada, e não há duplicação de joins. Porém, a consulta inclui 2025 como se fosse um ano completo: o SIHRD9 tem cobertura incompleta no fim de 2025, então a média desse ano pode ser enviesada e precisa ser identificada como parcial ou o ano excluído. Além disso, o SQL calcula a média sobre internações, não sobre pessoas únicas — distinção compatível com a unidade de análise do SIHRD9, mas que deve ficar clara ao interpretar o resultado.

### GT185 · Corrected · amostra

Quais sao os 10 hospitais com maior volume de internacoes em UTI?

Redação examinada — Quais são os 10 hospitais com maior volume de internações em UTI?

A consulta conta internações (uma linha por AIH) com MARCA_UTI > 0, que identifica uso de UTI, e agrupa por CNES para distinguir hospitais mesmo quando têm nomes iguais. Não há multiplicação nem exclusão causada pela junção, pois CNES tem cobertura total entre as tabelas. A SQL candidata atende à intenção original.

Conferência — O SQL corresponde à pergunta: conta internações (linhas da tabela internacao) com MARCA_UTI > 0, que identifica uso de UTI, e agrupa por CNES, tratando cada estabelecimento como hospital. O join por CNES tem cobertura integral e não duplica internações. Sem período especificado, usa toda a cobertura disponível da base (2008–2025); o trecho de 2025 é incompleto.

### GT186 · Corrected · amostra

Quais sao os 10 hospitais com maior numero absoluto de mortes?

A consulta conta as AIHs com MORTE = true por CNES e nome do hospital, sem multiplicar nem excluir internações: todas as internações têm correspondência em hospital.CNES. O agrupamento por CNES distingue estabelecimentos, e a ordenação descendente seleciona os maiores totais.

Conferência — A pergunta e a SQL são semanticamente consistentes: MORTE conta óbitos ocorridos durante a internação, o vínculo por CNES cobre 100% das internações e o agrupamento por CNES distingue os hospitais; COUNT(*) conta AIHs com óbito, sem duplicação no join. A unidade é internação/AIH, não pessoas únicas. O resultado abrange todo o período disponível (2008–2025), cujo fim de 2025 está incompleto; isso limita a interpretação temporal, mas não contradiz o pedido sem recorte de período. A listagem mostra apenas 5 linhas apesar de row_count 10, o que pode ser uma prévia truncada, não um problema demonstrado na SQL.

### GT187 · Corrected · amostra

Qual o valor total de internacoes por estado de residencia MA e RS?

Redação examinada — Qual o valor total de internações por estado de residência, MA e RS?

Soma monetária reexecutada em centavos (DECIMAL).

Conferência — A consulta é semanticamente consistente com a interpretação razoável de “valor total” como soma monetária de VAL_TOT. Soma uma linha por AIH (internação), usa MUNIC_RES para estado de residência e agrupa MA e RS; o join pela chave municipal não introduz duplicação. O filtro exclui corretamente estados fora do escopo. Os valores são nominais, mas a pergunta não pede comparação corrigida pela inflação.

### GT188 · Corrected · amostra

Quais regioes de saude do RS registraram mais internacoes de residentes?

Redação examinada — Quais são as 10 regiões de saúde do Rio Grande do Sul com mais internações de residentes no estado, considerando as internações registradas na base?

A consulta candidata conta corretamente internações por município de residência no RS, mas omite o LIMIT 10 presente na intenção original. A pergunta foi esclarecida para distinguir residência de local do hospital e explicitar o ranking das dez regiões. O filtro de região não nula evita apresentar valores sem região identificada como se fossem uma região de saúde.

Conferência — A pergunta esclarecida e o SQL são semanticamente consistentes: a junção usa MUNIC_RES, portanto agrupa as internações pela região de saúde de residência; SG_UF = 'RS' restringe os residentes ao estado; e COUNT(*) conta internações, não pessoas únicas, como pedido. A dimensão de municípios tem uma linha por código, então a junção não duplica internações. O filtro de região não nula exclui apenas registros sem classificação regional, que não poderiam ser atribuídos a uma região. Há uma discrepância na saída fornecida: lista 5 linhas, embora row_count seja 10; isso não altera a adequação do SQL, mas a listagem apresentada não mostra todas as dez regiões.

### GT189 · Corrected · amostra

Qual a media de medicos por mil habitantes por UF em 2021?

Redação examinada — Qual a média municipal de médicos por mil habitantes, por UF, em 2021?

A consulta candidata calcula uma razão entre os totais de médicos e população, ponderando os municípios pelo tamanho populacional. Isso não corresponde à média municipal de VL_MEDICOS_1000 solicitada na intenção original. A consulta substituta calcula a média simples das taxas municipais não nulas em 2021, agrupadas por UF.

Conferência — A pergunta final esclarece razoavelmente a intenção da original: calcular a média municipal do indicador de médicos por mil habitantes, agregada por UF, em 2021. O SQL usa VL_MEDICOS_1000 no nível município-ano, filtra NU_ANO = 2021 e calcula AVG por UF; só junta dimensões pelas chaves municipais e não introduz duplicação, pois socioeconomico tem uma linha por município e ano e municipios tem uma linha por município. O ano de 2021 está disponível e não há filtro de cobertura ou denominador conflitante: a métrica já é a taxa municipal armazenada. O filtro de sigla válida não altera o escopo esperado, e os 27 resultados são compatíveis com as 27 UFs.

### GT190 · Corrected · amostra

Quais municipios tiveram maior taxa de mortalidade infantil em 2021?

Redação examinada — Quais municípios tiveram as 10 maiores taxas de mortalidade infantil em 2021?

A redação candidata acrescenta um corte de pelo menos 1.000 nascidos vivos, que não pertence à intenção original e altera os municípios considerados no ranking. O SQL substituto classifica os municípios com taxa disponível em 2021 e retorna os dez maiores valores, conforme o escopo original.

Conferência — A pergunta final apenas torna explícito o pedido de retornar os 10 municípios com maiores taxas, preservando a pergunta original. A consulta usa VL_MORT_INFANTIL para 2021, ordena da maior para a menor e limita a 10; a junção pela chave municipal é adequada e inclui a UF para distinguir municípios homônimos. socioeconomico tem dados de 2021. Não há filtro material não solicitado nem duplicação esperada, pois há uma linha por município e ano. As taxas podem ser instáveis em municípios com poucos nascidos vivos, mas isso não invalida a consulta para o ranking pedido.

### GT191 · Unverifiable

Quais nacionalidades aparecem com maior volume de internacoes?

Redação examinada — Quais nacionalidades aparecem com maior volume de internações? Liste as 10 primeiras.

A consulta conta internações por nacionalidade e ordena pelo volume, conforme a intenção original. O limite de 10 explicita o pedido de maiores volumes; códigos rotulados como reservados não representam nacionalidades.

Conferência — A contagem representa internações por nacionalidade apenas para códigos que encontram correspondência em `nacionalidade`, pois o `JOIN` interno descarta códigos sem correspondência. O esquema não informa a cobertura dessa junção, então não é possível confirmar que o ranking inclua todas as nacionalidades registradas. Além disso, o resultado fornecido mostra 5 linhas, mas declara `row_count: 10`; assim, não é possível verificar a lista completa das 10 primeiras.

### GT192 · Corrected · amostra

Qual a distribuicao de internacoes por vinculo previdenciario?

Redação examinada — Qual a distribuição das internações por vínculo previdenciário informado?

A junção interna exclui o código 0, que representa vínculo não informado e corresponde a 99,99% dos registros. Assim, a consulta distribui apenas as internações com vínculo mapeado; explicitar esse escopo evita sugerir que a distribuição abrange todas as internações.

Conferência — A reformulação restringe razoavelmente a distribuição às internações com vínculo previdenciário informado. O JOIN à dimensão exclui os registros sem informação e conta internações, unidade compatível com a pergunta. A interpretação é, porém, apenas entre vínculos codificados: o campo está sem informação em 99,99% das internações, então a cobertura é ínfima e isso deve ser destacado. Há também uma inconsistência no resultado apresentado: row_count indica 6 linhas, mas rows lista 5.

### GT193 · Unverifiable

Qual a taxa de mortalidade por nivel de instrucao?

Redação examinada — Qual a taxa de mortalidade hospitalar por nível de instrução registrado, incluindo uma categoria para registros não informados ou não classificados?

A junção à esquerda mantém as internações cujos códigos de instrução não aparecem na dimensão, mas a consulta candidata as exibe com rótulo NULL. Como a dimensão cobre apenas os códigos 1 a 4 e o código 0 (não informado) é muito frequente, o resultado precisa identificar explicitamente essa categoria agrupada de códigos não classificados.

### GT194 · Invalid

Qual a evolucao anual das internacoes com gestacao de risco registrada?

GESTRISCO não mede gestação de risco: está marcado como TRUE em 99,70% das internações, inclusive em grande número de internações masculinas. Portanto, a série calculada não representa o construto solicitado e não há um campo substituto verificável no catálogo. Excluir.

### GT195 · Invalid

Qual a evolucao anual dos casos com VDRL positivo?

Redação examinada — Qual a evolução anual dos casos com VDRL positivo?

IND_VDRL indica apenas que o exame VDRL foi registrado; não informa resultado positivo. Portanto, a base não mede o construto solicitado. A redação candidata troca “VDRL positivo” por exame registrado, alterando a intenção. Além disso, usa o ano da alta, enquanto a intenção original especifica o ano de entrada. Não é possível corrigir a consulta para identificar positividade com os dados disponíveis.

### GT196 · Unverifiable

Qual a evolucao anual das internacoes por parto cesariano?

Redação examinada — Qual foi a evolução anual das internações com diagnóstico principal CID-10 O82 (parto por cesariana), considerando o ano de entrada?

A candidata substituiu o escopo original — internações com diagnóstico principal O82 — por uma lista de procedimentos. Isso altera o construto solicitado. A consulta corrigida restaura o critério diagnóstico, usa a tabela e o campo existentes no catálogo e mantém o ano de entrada explicitado na consulta original.

### GT197 · Corrected · amostra

Como as internacoes obstetricas se distribuem por faixa etaria?

Redação examinada — Como as internações com diagnóstico principal do capítulo O da CID-10 se distribuem por faixa etária: menores de 15, 15–19, 20–34, 35–49 e 50 anos ou mais?

A redação candidata não define o que caracteriza uma internação obstétrica, o que poderia ser interpretado como especialidade do leito. A pergunta esclarece que o construto original usa o diagnóstico principal do capítulo O. O SQL candidato implementa esse critério e as faixas etárias; IDADE está expressa em anos completos no catálogo, portanto não precisa ser substituído.

Conferência — O filtro DIAG_PRINC LIKE 'O%' identifica internações cujo diagnóstico principal pertence ao capítulo O, uma interpretação razoável de “internações obstétricas”. IDADE está armazenada em anos, as faixas do CASE correspondem às solicitadas e COUNT(*) conta internações sem duplicação por joins. O resultado cobre as altas de 2008–2025; 2025 está incompleto, portanto os totais representam o período disponível e não um ano de 2025 completo.

### GT198 · Unverifiable

Quais capitulos CID tem maior custo total de internacoes?

Redação examinada — Quais capítulos da CID-10, segundo o diagnóstico principal, têm o maior custo total nominal das internações? Liste todos em ordem decrescente de custo.

A consulta candidata não cobre os códigos de diagnóstico principal que existem apenas em cid_manuais; o LEFT JOIN com cid os agrupa sem capítulo, em vez de atribuí-los ao capítulo correto. A consulta corrigida inclui essa dimensão complementar e explicita que o agrupamento usa o diagnóstico principal e custos nominais. Ordena todos os capítulos, sem limite arbitrário.

### GT199 · Unverifiable

Quais procedimentos foram mais realizados em internacoes com UTI?

Redação examinada — Quais procedimentos tiveram mais registros em internações com UTI? Liste os 10 primeiros.

A candidata conta AIHs distintas, alterando a métrica da consulta original, que conta registros de procedimentos. O texto foi ajustado para explicitar essa métrica: linhas extras podem repetir o mesmo procedimento em internações longas. Também foi incluída a dimensão complementar, pois há códigos de procedimento que não constam em procedimentos; usar apenas essa tabela os excluiria. A junção com internacao usa a tabela e a chave canônicas.

### GT200 · Corrected

Qual a distribuicao de internacoes por tipo de UTI registrada?

Redação examinada — Qual a distribuição de internações por tipo de UTI registrada?

A consulta considera internações com MARCA_UTI diferente de zero e agrupa pela descrição do tipo de UTI. Como cada linha de internacao corresponde a uma AIH e a junção com marca_uti classifica o código registrado, COUNT(*) conta internações sem multiplicar o resultado.

Conferência — A pergunta pede a distribuição das internações por tipo de UTI registrada. MARCA_UTI representa uso e tipo de UTI, e excluir o valor 0 (não utilizou UTI) restringe corretamente a distribuição às internações com UTI. A junção com marca_uti rotula esses códigos; COUNT(*) conta internações, pois cada linha de internacao corresponde a uma AIH. O resultado apresenta contagens por categoria, incluindo a categoria de uso de mais de um tipo de UTI.

### GT201 · Ambiguous

Qual a taxa anual de mortalidade nas internacoes por COVID ou coronavirus?

Redação examinada — Qual a taxa anual de mortalidade durante a internação entre as AIHs cujo diagnóstico principal é B34.2 (B342) ou B97.2 (B972), agrupadas pelo ano de admissão?

A candidata agrupava pelo ano de alta, mas a consulta original define o recorte pelo ano de admissão; o SQL foi ajustado para preservar essa intenção e a pergunta explicita a convenção. Os códigos foram mantidos como diagnóstico principal, sem sugerir que cubram todos os casos de COVID-19.

Conferência — A unidade está coerente: cada linha de internacao é uma AIH, e a taxa calculada é a proporção de AIHs com MORTE=true entre as AIHs filtradas; não representa pessoas únicas. B342 é o código de coronavírus usado na prática nesta base, e acrescentar B972 é uma interpretação plausível de “COVID ou coronavirus”; o diagnóstico principal, porém, não equivale a confirmação laboratorial. Agrupar por DT_INTER corresponde à pergunta esclarecida sobre ano de admissão, embora a convenção da base para competência seja DT_SAIDA. O ponto material é que a consulta inclui 2025, cujo período está incompleto, sem ressalva: essa taxa anual não é comparável a anos completos. Além disso, a cobertura de B342 como COVID começa na prática em 2019, então os anos anteriores não devem ser interpretados como série de COVID.

### GT202 · Unverifiable

Quais faixas etarias tiveram maior taxa de mortalidade em internacoes por COVID ou coronavirus, considerando apenas faixas com mais de 10000 internacoes?

Redação examinada — Entre as internações com diagnóstico principal B34.2 ou B97.2 (códigos de infecção por coronavírus), quais faixas etárias (0–39, 40–49, 50–59, 60–69, 70–79 e 80 anos ou mais) tiveram as maiores taxas de mortalidade? Considere apenas faixas com mais de 10.000 internações.

A consulta calcula corretamente a mortalidade por faixa etária para os códigos indicados, usando IDADE em anos completos e contando AIHs. Porém, B34.2 e B97.2 não identificam especificamente COVID-19; a redação foi ajustada para declarar o escopo efetivamente medido, sem atribuir esses registros a COVID.

Conferência — A pergunta e o SQL são semanticamente consistentes: usam diagnóstico principal B342/B972 como recorte de coronavírus, MORTE para óbito durante a internação, IDADE já normalizada em anos, as faixas etárias especificadas e o limite estrito de mais de 10.000 internações. A análise é por internações, não por pessoas únicas, e não confunde diagnóstico principal com causa do óbito. Porém, o resultado fornecido é internamente inconsistente: há cinco linhas em `rows`, mas `row_count` informa seis; assim, não é possível validar a lista completa das faixas e taxas retornadas.

### GT203 · Ambiguous

Como a taxa de mortalidade por doencas respiratorias compara inverno e fora do inverno por ano?

Redação examinada — Como a taxa de mortalidade por doenças respiratórias compara os meses de junho a agosto (inverno) com os demais meses, por ano de internação (entrada)?

A consulta usa corretamente internações com diagnóstico principal iniciado por J, calcula óbitos durante a internação como proporção das internações e agrupa pelo ano e período da data de entrada. Especificar os meses que definem “inverno” elimina a ambiguidade; a SQL candidata já está correta para essa interpretação.

Conferência — A taxa é calculada coerentemente como óbitos durante a internação sobre internações cujo diagnóstico principal começa por J, agrupadas pelo ano de entrada e comparando junho–agosto aos demais meses. Porém, esse recorte não representa necessariamente todas as doenças respiratórias: a COVID-19 nesta base é codificada como B342, fora do capítulo J, então fica excluída. Além disso, os resultados incluem 2025, período incompleto, e não sinalizam essa limitação de cobertura.

### GT204 · Invalid

Quais sao os 3 CIDs com maior taxa de mortalidade em cada estado MA e RS, considerando CIDs com mais de 1000 internacoes?

Redação examinada — Quais são os 3 CIDs principais com maior taxa de mortalidade hospitalar entre as internações de pacientes residentes no Maranhão (MA) e no Rio Grande do Sul (RS), considerando apenas CIDs com mais de 1.000 internações em cada estado? Em caso de empate na taxa e no número de internações, ordenar pelo código CID.

A pergunta não esclarecia se o estado era o de residência ou o do hospital; explicitei residência, correspondente ao campo usado na consulta candidata. A candidata agrupava pela descrição, que pode não identificar univocamente um CID, e não incluía os códigos ausentes da dimensão cid. A consulta revisada agrupa pelo código do diagnóstico principal, busca descrições também em cid_manuais e define um desempate determinístico. A taxa é de óbitos por AIH entre as internações residentes no estado, não uma taxa de mortalidade populacional.

Conferência — A consulta usa uma definição coerente com a pergunta esclarecida: conta internações por diagnóstico principal e UF de residência, calcula óbitos hospitalares sobre internações e aplica o limite estrito de mais de 1.000 internações por CID e estado. Os joins não duplicam as internações; a junção interna com municípios não afeta MA ou RS, e o CID de causa do óbito não é necessário para essa taxa. Porém, o resultado fornecido contém apenas dois CIDs para RS, embora a pergunta peça três. `rn <= 3` retorna até três, não garante três; assim, a resposta apresentada não satisfaz integralmente o pedido. A unidade é internação, não pessoa única.

### GT205 · Corrected · amostra

Quais municipios do RS tem taxa de uso de UTI acima da media estadual, considerando apenas municipios com mais de 1000 internacoes?

Redação examinada — Quais municípios do RS de residência dos pacientes têm taxa de uso de UTI acima da média estadual, considerando apenas municípios com mais de 1.000 internações de residentes?

A consulta usa MUNIC_RES, portanto identifica o município de residência do paciente, não o local do atendimento. A pergunta foi esclarecida para corresponder a esse critério. A taxa estadual calculada é ponderada pelo número de internações, e MARCA_UTI diferente de zero identifica uso de UTI. A consulta não precisa ser substituída.

Conferência — A pergunta esclarecida especifica municípios de residência, e o SQL usa MUNIC_RES e filtra RS. A taxa é calculada como internações com MARCA_UTI diferente de zero sobre todas as internações de residentes — uso de UTI, não faturamento —; o limite estrito de mais de 1.000 internações e a comparação com a taxa estadual ponderada pelo total de internações são coerentes. A consulta considera todo o período disponível na base, 2008–2025; como o fim de 2025 está incompleto, os resultados devem ser entendidos nesse escopo, sem interpretar o último ano como completo.

### GT206 · Unverifiable

Qual a razao anual entre uso de UTI em pacientes com 65 anos ou mais e pacientes com menos de 65 anos?

Redação examinada — Para cada ano de alta, qual foi a razão entre a proporção de internações com uso de UTI entre pacientes com 65 anos ou mais e essa proporção entre pacientes com menos de 65 anos?

A consulta calcula uma razão entre proporções de internações com UTI, não uma razão entre contagens; a pergunta foi explicitada para evitar essa ambiguidade e também especifica o ano de alta, convenção temporal usada pela consulta. IDADE está em anos completos, e MARCA_UTI > 0 identifica uso de UTI.

### GT207 · Unverifiable

Quais diagnosticos tiveram maior custo total de UTI entre internacoes que resultaram em obito?

Redação examinada — Quais diagnósticos tiveram maior custo total de UTI entre internações que resultaram em óbito? Liste os 10 primeiros.

A consulta candidata agrupa apenas pela descrição e, para códigos ausentes de cid, cria um único grupo NULL que mistura diagnósticos distintos. A junção com cid_manuais cobre códigos documentados fora de cid; o código do diagnóstico também é incluído na granularidade e serve de rótulo de fallback. Mantive o filtro de custo de UTI positivo, o limite mínimo de volume e a ordenação e quantidade solicitadas.

### GT208 · Unverifiable

Quais diagnosticos apresentam maior diferenca de permanencia media entre criancas e adultos, considerando diagnosticos com pelo menos 1000 internacoes em cada grupo?

Redação examinada — Quais códigos de diagnóstico CID-10 apresentam a maior diferença absoluta na permanência média entre crianças (menores de 18 anos) e adultos (18 anos ou mais), considerando apenas códigos com pelo menos 1.000 internações em cada grupo? Liste os 10 primeiros, com o código e a descrição.

A candidata calcula a comparação por código CID, mas não exibe o código; descrições podem não identificar univocamente cada diagnóstico. A pergunta foi especificada como comparação por código CID-10, preservando o corte etário, os mínimos por grupo e o limite de 10. O SQL inclui códigos ausentes da dimensão cid por meio de cid_manuais e usa desempate determinístico. A idade está documentada em anos completos e a granularidade da fato é uma linha por AIH.

### GT209 · Corrected · amostra

Qual hospital tem maior taxa de mortalidade por especialidade, considerando apenas combinacoes com mais de 1000 internacoes?

Redação examinada — Para cada especialidade de leito registrada na AIH, qual hospital executante teve a maior taxa de mortalidade entre as combinações hospital-especialidade com mais de 1.000 internações? Inclua todos os hospitais empatados na maior taxa.

A consulta candidata associa internacao.ESPEC à dimensão especialidade, mas o catálogo alerta que essas codificações são diferentes; esse join atribui rótulos incorretos e pode excluir internações. A substituição usa os rótulos documentados para ESPEC e considera o hospital executante. Também retorna todos os empatados na maior taxa por especialidade, em vez de escolher arbitrariamente um único hospital.

Conferência — O SQL corresponde à pergunta esclarecida: agrupa internações por código de especialidade da AIH e hospital executante, mantém combinações com mais de 1.000 internações e seleciona todas as empatadas na maior taxa de óbito dentro de cada especialidade. Usa corretamente ESPEC sem juntá-la à dimensão incompatível `especialidade`, define a taxa com MORTE e conta internações — não pessoas únicas. A junção por CNES tem cobertura integral e não duplica linhas. O resultado abrange o período disponível na base (2008–2025), cujo final de 2025 é incompleto; essa ressalva limita a interpretação temporal, mas não contradiz o escopo amplo da pergunta.

### GT210 · Corrected · amostra

Qual procedimento mais frequente em cada capitulo CID?

Redação examinada — Para cada capítulo CID do diagnóstico principal com internações e procedimentos registrados, qual procedimento realizado aparece mais vezes nas linhas de procedimentos? Inclua todos os procedimentos empatados na primeira posição de cada capítulo.

A consulta candidata conta linhas de procedimentos, em consonância com a pergunta, e preserva empates com RANK. Porém, agrupa apenas pelo nome: descrições compartilhadas por códigos distintos podem fundir procedimentos e alterar o vencedor. Corrigi o agrupamento para usar PROC_REA e incluí o código no resultado. A pergunta delimita os capítulos com registros observados, pois os INNER JOINs não produzem linhas para capítulos sem internações ou procedimentos correspondentes.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta final esclarece de forma compatível com a pergunta original que a frequência é contada em linhas de procedimentos, não em pessoas únicas nem em internações distintas. O SQL conta essas linhas por capítulo do diagnóstico principal e código de procedimento; os joins usam as tabelas fato e incluem os complementos manuais de CID e procedimentos. RANK() com posicao = 1 preserva empates. Portanto, o resultado responde à interpretação declarada para os capítulos com correspondências registradas.

### GT211 · Corrected · amostra

Qual percentual de internacoes de cada ano entre 2019 e 2023 foi por capitulo CID?

Redação examinada — Qual percentual das internações ocorridas em cada ano de 2019 a 2023 corresponde a cada capítulo CID, considerando o ano da data de internação?

A candidata usa o ano da alta, mas a intenção original especifica internações por ano, isto é, pelo ano de entrada. A pergunta explicita essa convenção. A junção com cid_manuais permite classificar diagnósticos principais ausentes de cid sem excluir internações do denominador.

Conferência — A pergunta final preserva o pedido original e esclarece que o ano é o da data de internação; o SQL usa DT_INTER e limita corretamente 2019–2023. Conta linhas de internacao, cuja unidade é uma AIH/internação, e agrupa o diagnóstico principal pelo capítulo CID, combinando cid e cid_manuais com LEFT JOIN para não descartar códigos complementares. O percentual é calculado sobre o total de internações de cada ano, incluindo todos os grupos retornados; não há filtro adicional nem junção que multiplique internações.

### GT212 · Ambiguous

Em qual combinacao de estado e ano MA/RS ocorreu a maior taxa de mortalidade em internacoes com UTI?

Redação examinada — Entre as internações de pacientes residentes no Maranhão ou no Rio Grande do Sul que utilizaram UTI, em qual estado e ano de internação ocorreu a maior taxa de mortalidade? Apresente todos os resultados empatados.

A redação candidata não distinguia estado de residência de estado do hospital nem definia qual ano usar. A intenção original e seu SQL indicam residência do paciente e ano de admissão; a consulta candidata havia trocado o ano para a alta. Corrigi essas convenções na pergunta e no SQL. MARCA_UTI > 0 identifica uso de UTI. LIMIT 1 poderia descartar combinações empatadas, então a consulta retorna todos os máximos.

Conferência — A unidade, o filtro MARCA_UTI > 0 e a taxa (óbitos por internação com UTI) correspondem à pergunta; usar residência é uma interpretação razoável, e DT_INTER corresponde ao ano de entrada. Porém, a consulta inclui 2025, que está incompleto na base. Como compara taxas anuais para identificar o máximo sem ressalvar essa cobertura parcial, a combinação retornada não estabelece sem ambiguidade o maior valor entre anos completos.

### GT213 · Corrected · amostra

Como a taxa de mortalidade compara internacoes de urgencia e eletivas por faixa etaria?

Redação examinada — Como a taxa de mortalidade compara internações de urgência e eletivas por faixa etária (menores de 18, 18-39, 40-59, 60-79, 80 ou mais)?

A consulta usa a tabela correta e compara óbitos por internação faturada nas faixas etárias e nos dois tipos de caráter solicitados. IDADE está em anos completos; o filtro inclui apenas urgência e eletivas, e o denominador é o total de internações em cada grupo.

Conferência — A pergunta final preserva a original. O SQL compara corretamente a mortalidade por internação (MORTE / total de internações) entre urgência (CAR_INT=2) e eletivas (CAR_INT=1), nas faixas etárias solicitadas. IDADE está normalizada em anos, e <18 inclui corretamente idade 0. A unidade é internação, não pessoa única; não há joins que dupliquem linhas nem perda de cobertura por joins. O filtro exclui apenas outros caracteres de internação, não pedidos. O resultado agrega todo o período disponível, incluindo 2025 incompleto; essa abrangência deve ser considerada ao interpretar a taxa, mas não contradiz a pergunta. Não se usa CID_MORTE nem se confunde diagnóstico principal com causa do óbito.

### GT214 · Unverifiable

Quais hospitais com mais de 5000 internacoes tem custo medio e taxa de mortalidade acima da media geral?

Redação examinada — Quais hospitais com mais de 5.000 internações na base SIHRD9, de 2008 a 2025, têm custo médio da AIH e taxa de mortalidade acima das respectivas médias gerais?

A candidata mudou a intenção de listar os hospitais para contar quantos são, então restaurei a listagem e removi o limite arbitrário de 10 resultados. A consulta usa a tabela correta e compara a mortalidade sobre todas as internações, sem restringir o denominador às linhas com VAL_TOT informado; a média de custo considera os valores não nulos. O corte de mais de 5.000 internações também conta todas as AIHs por hospital.

### GT215 · Unverifiable

Quais municipios tiveram crescimento de internacoes em todos os anos de 2019 a 2021?

Redação examinada — Quais municípios de residência tiveram aumento no número de internações do SUS em cada ano, de 2019 para 2020 e de 2020 para 2021, considerando o ano da alta? Agrupe os códigos de regiões administrativas do Distrito Federal como Brasília.

A intenção original pede a lista dos municípios, mas a candidata foi alterada para retornar apenas uma contagem. A consulta substituta restaura a lista e remove o limite arbitrário de 10 resultados. A pergunta explicita a convenção temporal da alta e a consolidação dos códigos de regiões administrativas do DF em Brasília, mantidas pela consulta.

### GT216 · Corrected · amostra

Qual a media movel de 3 anos da taxa de mortalidade no RS?

Redação examinada — Qual é, de 2008 a 2023, a média móvel simples de até três anos da proporção anual de internações encerradas por óbito entre as internações de residentes no Rio Grande do Sul, agrupadas pelo ano da alta?

A consulta candidata calcula a proporção de AIHs encerradas por óbito entre as internações de residentes no RS, usando o ano da alta e a média das taxas anuais em uma janela de até três anos. A redação original não definia se o recorte temporal era por admissão ou alta nem se RS se referia à residência ou ao local do atendimento. A pergunta final explicita as convenções usadas e distingue essa medida de uma taxa de mortalidade populacional.

Conferência — A pergunta esclarecida define uma proporção anual de internações encerradas por óbito, por ano da alta, entre internações de residentes no RS, e uma média móvel simples de até três anos. O SQL corresponde a essa unidade e aos denominadores: conta internações (não pessoas únicas), usa MORTE para identificar óbito na internação e MUNIC_RES para selecionar residência. A janela inclui o ano corrente e até os dois anteriores; portanto, nos primeiros anos calcula a média dos anos disponíveis. O período 2008–2023 não sofre perda pela dimensão tempo, que não é usada. O filtro após o LEFT JOIN exclui municípios sem correspondência, mas, conforme o esquema, essa lacuna é específica de códigos do DF, não do RS. A métrica é proporção de internações com óbito, não uma taxa populacional.

### GT217 · Corrected

Quais capitulos CID tem custo medio acima da media geral e mais de 100000 internacoes?

Redação examinada — Quais capítulos da CID-10 têm custo médio por internação acima da média geral e mais de 100.000 internações?

A candidata usa a tabela correta e preserva os critérios de comparação, mas a dimensão cid não contém 2.732 códigos de diagnóstico principal presentes em cid_manuais. O LEFT JOIN sem esse complemento deixa esses diagnósticos sem capítulo e não os contabiliza nas categorias correspondentes. A consulta corrigida reúne as duas dimensões; a média geral considera todas as internações com VAL_TOT informado, e a contagem é de internações (AIHs).

Conferência — A pergunta e o SQL são semanticamente consistentes: usam o diagnóstico principal para atribuir cada AIH a um capítulo CID, com os códigos complementares incluídos, e comparam a média de VAL_TOT por internação à média geral calculada sobre a mesma base de AIHs com VAL_TOT não nulo. A contagem é de internações/AIHs, não de pessoas únicas, como pede a pergunta. O escopo é todo o período disponível na base, sem restrição temporal; os rótulos de capítulo funcionam como agrupamento dos capítulos. A interpretação de custo como valor total faturado é razoável; os valores são nominais, não ajustados pela inflação.

### GT218 · Unverifiable

Quais diagnosticos tiveram maior crescimento percentual de internacoes do periodo 2015-2019 para 2020-2023?

Redação examinada — Quais diagnósticos, entre os que tiveram pelo menos 1000 internações com alta em 2015-2019, tiveram maior crescimento percentual no número de internações com alta em 2020-2023? Liste os 10 primeiros.

O SQL candidato usa DT_SAIDA, enquanto a pergunta não dizia se os períodos eram definidos pela entrada ou pela alta; a versão final explicita a convenção de alta, adequada ao recorte temporal padrão do catálogo. A junção interna entre os períodos excluía diagnósticos sem internações no segundo período, embora estes devam ter contagem zero para calcular o crescimento. A junção apenas com cid também deixava sem descrição códigos presentes em cid_manuais; a consulta revisada inclui esses códigos e usa ordenação secundária para desempatar.

### GT219 · Unverifiable

Quais diagnosticos tiveram maior aumento na taxa de mortalidade entre 2008-2012 e 2019-2023?

Redação examinada — Quais diagnósticos, entre os que tiveram pelo menos 1.000 internações em cada período, apresentaram o maior aumento, em pontos percentuais, na taxa de óbito durante a internação? Considere o período pela data de alta: 2008–2012 versus 2019–2023. Liste os 10 primeiros.

A intenção original compara taxas por período, mas não definia se o ano era o da admissão ou o da alta. O catálogo recomenda usar DT_SAIDA para recortes temporais; por isso a pergunta explicita o critério de alta. A redação candidata já esclarece corretamente o limite de 1.000 internações e o resultado solicitado. A consulta passa a identificar os diagnósticos pelo código, evita excluir códigos ausentes da dimensão principal e usa o código como rótulo alternativo quando não há descrição nas dimensões.

### GT220 · Ambiguous

Qual a distribuicao mensal percentual das internacoes respiratorias e nao respiratorias?

Redação examinada — Qual a distribuição mensal percentual das internações respiratórias e não respiratórias, considerando a data de entrada da internação?

A consulta candidata preserva o construto: agrupa internações por mês de entrada e classifica como respiratórias as que têm diagnóstico principal iniciado por J; o percentual é calculado dentro de cada mês. Ajustei apenas a função de extração do mês para a forma DuckDB indicada no catálogo e removi a condição sobre DT_INTER, que não é necessária porque a coluna é DATE e está preenchida no fato.

Conferência — A data de entrada (DT_INTER) é coerente com o esclarecimento, e a porcentagem calculada compara os dois grupos dentro de cada mês, agregando todos os anos. Porém, o SQL define internações respiratórias apenas por DIAG_PRINC LIKE 'J%'. Isso exclui diagnósticos de COVID-19 codificados como B342, que não pertence ao capítulo J, podendo distorcer materialmente o grupo respiratório. A pergunta não especifica essa definição clínica nem como tratar esse diagnóstico; portanto, não é possível confirmar equivalência semântica.

### GT221 · Corrected · amostra

Quais sao os 5 hospitais por estado MA e RS com maior taxa de mortalidade em internacoes com UTI, considerando mais de 500 internacoes em UTI?

Redação examinada — Em cada estado, Maranhão e Rio Grande do Sul, quais são os cinco hospitais com maior taxa de óbito nas internações com uso de UTI? Considere o estado do estabelecimento e apenas hospitais com mais de 500 internações com uso de UTI.

Taxa sem arredondamento na janela; duas casas somente na coluna exibida. Conferidos cinco hospitais de cada UF.

Conferência — São cinco hospitais por estado. Conferidos o SQL e o resultado para a redação final.

### GT222 · Unverifiable

Quais municipios tiveram maior taxa de internacao por mil habitantes em 2021?

Redação examinada — Quais são os 10 municípios com maior taxa de internações no SUS por mil habitantes em 2021, considerando internações com alta em 2021, o município de residência do paciente e a população municipal de 2021?

A candidata acrescentou sem justificativa um mínimo de 10 mil habitantes e agregou códigos de regiões administrativas do DF a Brasília, alterando o escopo municipal. Também usa alta, enquanto o SQL original usa entrada; como a base recomenda DT_SAIDA para recortes temporais, a pergunta final explicita internações com alta em 2021. A consulta corrigida mantém como denominador a população municipal de 2021 e não combina códigos ausentes da dimensão de municípios.

### GT223 · Corrected

Como a taxa de internacao por mil habitantes em 2021 varia por quintil de PIB per capita?

Redação examinada — Como varia, por quintil de PIB per capita de 2021, a taxa de AIHs por mil habitantes entre os municípios com PIB per capita e população disponíveis nesse ano? Considere as internações iniciadas em 2021 e o município de residência do paciente.

A intenção e a métrica são compatíveis com a contagem de AIHs por população municipal, mas a pergunta original não especificava se o ano se refere à admissão ou à alta, nem se o município é o de residência ou o do hospital. O texto final explicita admissão e residência, conforme os campos usados pela consulta. Acrescentei o código municipal como desempate na ordenação dos quintis para tornar a atribuição determinística quando municípios têm o mesmo PIB per capita.

Conferência — A pergunta esclarecida e o SQL são semanticamente consistentes: os quintis são formados pelo PIB per capita de 2021 entre municípios com PIB informado e população positiva; o numerador conta AIHs de internações iniciadas em 2021 (DT_INTER) por município de residência; e a taxa é o total de AIHs dividido pela população somada de cada quintil, por mil habitantes. O LEFT JOIN preserva municípios sem AIHs registradas, e o escopo explícito limita a análise aos municípios com dados socioeconômicos disponíveis. A métrica conta internações/AIHs, não pessoas únicas.

### GT224 · Unverifiable

Como a taxa de mortalidade hospitalar em 2021 varia por quintil de leitos SUS por mil habitantes?

Redação examinada — Como a taxa de mortalidade hospitalar em internações com alta em 2021 varia entre quintis de municípios de residência, classificados pelo número de leitos SUS por mil habitantes em 2021?

A consulta candidata usa a data de internação, mas a convenção da base para recortes anuais é a data de alta; a pergunta foi explicitada para essa convenção e para classificar municípios pela residência dos pacientes. O desempate pelo código municipal torna a distribuição em quintis determinística quando há valores iguais. Além disso, o resultado fornecido mostra apenas quatro grupos, embora NTILE(5) deva produzir cinco quintis para uma população não vazia; esse resultado não valida a estratificação apresentada.

### GT225 · Corrected · amostra

Qual a taxa de mortalidade por sexo e faixa etaria nas internacoes por COVID ou coronavirus?

Redação examinada — Qual a taxa de óbito durante a internação, por sexo e faixa etária (0–39, 40–59, 60–79 e 80 anos ou mais), entre as internações cujo diagnóstico principal esteja codificado como B34.2 ou B97.2?

A consulta calcula corretamente a proporção de óbitos por internação, sexo e faixa etária, e a junção com sexo não exclui os códigos presentes no fato. Porém, B34.2 e B97.2, usados pela consulta original, não definem por si só internações por COVID-19. A pergunta foi ajustada para nomear precisamente os códigos analisados, sem atribuir a eles um significado mais amplo.

Conferência — A pergunta esclarecida e o SQL são semanticamente consistentes: contam internações com diagnóstico principal B342 ou B972, agrupam por sexo e pelas faixas etárias pedidas, e calculam óbitos durante a internação divididos pelo total de internações de cada grupo. IDADE está em anos; a junção com sexo não duplica internações e respeita o mapeamento do fato (1 masculino, 3 feminino). A métrica usa MORTE, não CID_MORTE: portanto mede óbito durante a internação, não sua causa. O escopo temporal é toda a base, sem recorte de ano, e não há filtro temporal não solicitado.

### GT226 · Invalid

Quais procedimentos cobrem 80% dos procedimentos em internacoes com UTI?

Redação examinada — Quais procedimentos realizados em internações com UTI, ordenados do mais frequente ao menos frequente, respondem juntos por pelo menos 80% do volume de procedimentos? Inclua o procedimento que ultrapassar o limite de 80%.

A candidata conta AIHs distintas por procedimento, que mede internações com aquele procedimento, não o volume de procedimentos realizados. A pergunta original trata do volume de procedimentos; por isso, a consulta conta as linhas de realização, sem deduplicar AIHs. Também inclui os códigos presentes apenas em procedimentos_manuais, pois o INNER JOIN à dimensão procedimentos os excluiria. O filtro inclui o procedimento que cruza o limite de 80%, mantendo a intenção de cobertura acumulada.

Conferência — O filtro de internações com UTI está correto (`MARCA_UTI > 0`), e a soma acumulada inclui o procedimento que cruza 80%. Porém, a consulta agrupa apenas pelo nome (`COALESCE(n.NOME_PROC, ip.PROC_REA)`), não pelo código PROC_REA. Como nomes podem ser compartilhados por códigos distintos, isso funde procedimentos e pode alterar frequências e a lista que alcança 80%. Além disso, `COUNT(*)` mede linhas de procedimento, incluindo repetições do mesmo procedimento numa AIH; portanto, o resultado representa volume de linhas registradas, não necessariamente procedimentos distintos por internação. A pergunta original não especifica essa unidade, embora a interpretação como volume de registros seja razoável.

### GT227 · Corrected · amostra

Quais sao os 3 procedimentos mais realizados por sexo e faixa etaria?

Redação examinada — Quais são os três procedimentos com maior número de internações para cada combinação de sexo e faixa etária (menor de 18 anos, 18 a 64 anos e 65 anos ou mais)? Conte cada AIH uma única vez por procedimento.

A redação candidata esclarece a unidade de contagem: cada AIH conta uma vez por procedimento, evitando contar linhas repetidas de internacao_procedimento como realizações distintas. O SQL candidato usa a tabela e a chave corretas, inclui os procedimentos das tabelas complementares e desempata pela ordem do código. A consulta original usava uma tabela inexistente no catálogo, contava linhas e podia excluir procedimentos sem correspondência na dimensão principal.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta final esclarece razoavelmente a original: define faixas etárias, combinações por sexo e faixa e a unidade como internações (AIHs), não pessoas únicas. O SQL é semanticamente consistente: IDADE já está em anos, SEXO mapeia os códigos existentes do fato, e COUNT(DISTINCT N_AIH) conta cada AIH uma vez por código de procedimento, mesmo com linhas repetidas na tabela de procedimentos. Os agrupamentos por código evitam fundir procedimentos distintos; as dimensões de procedimentos são unidas por LEFT JOIN, preservando códigos sem rótulo. O escopo temporal é toda a base disponível (2008–2025), sem filtro temporal solicitado; os totais incluem 2025, cujo fim está incompleto. A saída indica 18 linhas, compatível com até três resultados para cada uma das seis combinações, embora a lista exibida contenha apenas cinco linhas.

### GT228 · Ambiguous

Quantas internacoes ocorreram com estado de residencia diferente do estado do hospital por ano?

Redação examinada — Quantas internações tiveram a UF de residência do paciente diferente da UF do hospital, agrupadas pelo ano de internação?

A consulta candidata conta por ano de alta (DT_SAIDA), mas a consulta original define o ano pela data de internação (DT_INTER); a pergunta foi esclarecida para preservar essa intenção. O tratamento dos códigos 5300xx do DF como Brasília permite comparar as UFs sem perder esses registros nas junções.

Conferência — A comparação das UFs é adequada: o join por CNES identifica o hospital, e o mapeamento das regiões administrativas do DF para Brasília evita perder esses registros na junção municipal. Porém, a pergunta original não especifica se o ano deve ser o da entrada (DT_INTER) ou o da alta (DT_SAIDA); o SIHRD9 recomenda DT_SAIDA como competência, salvo pedido explícito pela data de entrada. A reformulação como “ano de internação” não esclarece isso de modo inequívoco, e os totais anuais podem mudar conforme o critério. Além disso, o ano de 2025 está incompleto, o que deve ser sinalizado se seus resultados forem apresentados.

### GT229 · Corrected

Quais pares de estado de residencia e estado do hospital tiveram maior volume de internacoes interestaduais?

Redação examinada — Quais são os 10 pares de UF de residência do paciente e UF do hospital com maior volume de internações interestaduais, considerando as altas de 2008 a 2025? O ano de 2025 está incompleto.

A consulta candidata preserva o construto: compara a UF de residência com a UF do hospital, exclui pares da mesma UF e trata códigos de regiões administrativas do DF como Brasília. Não é necessário substituir o SQL. Esclareci que o recorte temporal usa todo o período disponível e que 2025 está incompleto, para evitar interpretar seus totais como um ano completo.

Reexecução isolada após atingir o limite de recursos da primeira passagem.

Conferência — A pergunta refinada preserva o sentido da original e especifica o top 10 e o período. A base cobre altas (DT_SAIDA) de 2008 a 2025; portanto, a ausência de filtro temporal explícito no SQL não amplia o período, e a pergunta avisa que 2025 está incompleto. A consulta compara corretamente a UF de residência (MUNIC_RES) com a UF do hospital (MUNIC_MOV), exclui pares intrastaduais e conta internações, que é a unidade disponível — não pessoas únicas. Os joins com hospital e municípios, incluindo a normalização dos códigos de regiões administrativas do DF para Brasília, são adequados para obter as UFs sem duplicar internações nem excluir esses casos.

### GT230 · Corrected · amostra

Qual o custo medio por dia calendario de internacao por especialidade e desfecho de morte?

Redação examinada — Qual é o custo médio por dia-calendário de internação, calculado pela média do custo total por dia de cada AIH, por especialidade do leito conforme a classificação da AIH e por desfecho (óbito ou não durante a internação)? Inclua a quantidade de internações em cada grupo.

A candidata evita corretamente a junção inválida entre internacao.ESPEC e a dimensão especialidade: ESPEC usa o domínio da AIH, não o da tabela de especialidades do CNES. Porém, omite a contagem de internações solicitada no SQL original. Também removi o limiar arbitrário de 1.000 internações e acrescentei ao texto que a especialidade é a classificação do leito na AIH e que o desfecho é o óbito durante a internação.

Conferência — O SQL corresponde à interpretação explicitada na pergunta: calcula, para cada AIH, VAL_TOT dividido pelos dias-calendário inclusivos entre entrada e saída; depois tira a média desses custos diários e conta as internações por ESPEC segundo a classificação da AIH e por MORTE. A classificação é codificada corretamente sem juntar à dimensão incompatível `especialidade`, e não há joins que dupliquem internações. O resultado agrega o período disponível na base (2008–2025); os valores são nominais, sem ajuste inflacionário, e 2025 está incompleto.

### GT231 · Unverifiable

Qual percentual de internacoes possui diagnostico secundario preenchido por ano e por desfecho?

Redação examinada — Qual percentual de internações possui ao menos um diagnóstico secundário registrado, por ano da alta e por desfecho (óbito ou sem óbito)?

A candidata usa apenas DIAGSEC1, deixando de contar diagnósticos registrados nas demais colunas DIAGSEC2–9. No SIHRD9, DIAG_SECUN contém dados reais até 2014 e placeholders a partir de 2015, quando os diagnósticos secundários passam a estar nas colunas DIAGSEC1–9; por isso, a medida considera qualquer desses campos preenchido, excluindo placeholders. O ano foi definido como ano da alta, conforme a convenção temporal da base.

### GT232 · Unverifiable

Quantos registros com idade zero parecem inconsistentes com data de nascimento e data de internacao por ano?

Redação examinada — Quantos registros com IDADE igual a zero têm pelo menos 365 dias entre a data de nascimento e a data de internação, por ano da internação?

A consulta corresponde ao critério definido para a métrica: conta internações com IDADE = 0 e intervalo de pelo menos 365 dias entre NASC e DT_INTER, agrupadas pelo ano da internação. A redação foi esclarecida para explicitar esse limiar; o SQL candidato não precisa de alteração.

Conferência — A pergunta final e o SQL são semanticamente consistentes: contam registros de internação com IDADE = 0 e intervalo de pelo menos 365 dias entre NASC e DT_INTER, agrupados pelo ano de DT_INTER. Porém, o resultado informa row_count = 6, enquanto lista apenas cinco linhas; não é possível verificar a saída apresentada.

### GT233 · Unverifiable

Quais codigos de municipio de residencia sem correspondencia aparecem com maior volume de internacoes?

Redação examinada — Quais são os 10 códigos de município de residência sem correspondência na dimensão de municípios com maior volume de internações?

A consulta candidata identifica corretamente códigos de residência sem correspondência e conta internações sem multiplicação pelo join. Porém, omite o limite de 10 presente na intenção original; a pergunta foi explicitada para corresponder a esse limite. Os códigos sem correspondência incluem códigos de regiões administrativas do DF ausentes da dimensão.

### GT234 · Corrected

Quais capitulos CID concentram mais internacoes de alto custo acima do percentil 99 do valor total?

Redação examinada — Quais são os 10 capítulos CID com mais internações de alto custo, considerando internações com valor total acima do percentil 99 do valor total?

Soma monetária reexecutada em centavos (DECIMAL).

Conferência — A pergunta final preserva a intenção da original e torna explícito o recorte de alto custo: internações com VAL_TOT acima do percentil 99 calculado sobre os valores não nulos de toda a base. O SQL conta internações — uma linha por AIH —, atribui cada uma ao capítulo do diagnóstico principal e soma VAL_TOT nesse mesmo recorte. O complemento cid_manuais cobre códigos ausentes de cid, sem duplicar códigos; não há joins que multipliquem internações. Portanto, a unidade, o denominador do percentil e o período correspondem ao escopo pedido.
