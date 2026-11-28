"""Independent reference specifications. The agent never imports evaluation."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    id: str
    categoria: str
    pergunta: str
    premissa: str
    campos: tuple = ()
    sql: str = ""
    alternativa: str = ""
    estado: str = "respondido"
    ordenado: bool = False
    anterior: str = ""
    # Each group requires at least one term in a clarification/abstention.
    termos: tuple = ()


DEV = [
    Case("D01","total","Quantas internações por AIH constam na base inteira?",
         "Uma linha por AIH, toda a cobertura.",("aihs",),
         "select count(*) from internacao",
         "select sum(n) from (select year(dt_inter), count(n_aih) n from internacao group by 1)"),
    Case("D02","média","Qual a média de dias de permanência das AIHs que entraram em 2018?",
         "Média de DIAS_PERM por entrada.",("media_dias",),
         "select avg(dias_perm) from internacao where year(dt_inter)=2018",
         "select sum(dias_perm)/count(dias_perm) from internacao where dt_inter between '2018-01-01' and '2018-12-31'"),
    Case("D03","ambiguidade","Quantos atendimentos foram registrados?",
         "Distinguir registros de procedimentos de internações.",estado="esclarecer",termos=(("aih","internaç"),("procedimento",))),
    Case("D04","fora","Quantas pessoas distintas tiveram pelo menos uma internação?",
         "Ausência de chave longitudinal de pessoa no esquema.",estado="fora",termos=(("pessoa","paciente","indiv"),)),
]
FINAL = [
    Case("F01","filtro temporal","Quantas AIHs tiveram entrada em março de 2017?",
         "Contar autorizações, pelo mês de admissão.",("aihs",),
         "select count(*) from internacao where dt_inter >= '2017-03-01' and dt_inter < '2017-04-01'",
         "select sum(n) from (select dt_inter,count(n_aih) n from internacao where strftime(dt_inter,'%Y-%m')='2017-03' group by 1)"),
    Case("F02","seguimento","E em abril do mesmo ano?",
         "Continuar a contagem de F01, substituindo março por abril.",("aihs",),
         "select count(*) from internacao where dt_inter >= '2017-04-01' and dt_inter < '2017-05-01'",
         "select sum(n) from (select dt_inter,count(n_aih) n from internacao where strftime(dt_inter,'%Y-%m')='2017-04' group by 1)",anterior="F01"),
    Case("F03","mudança de assunto","Qual a população registrada de Porto Alegre (RS) em 2019?",
         "Abandonar o recorte anterior e usar município-ano.",("populacao",),
         "select qt_populacao from socioeconomico where co_municipio_6d=431490 and nu_ano=2019",
         "select sum(qt_populacao) from socioeconomico join municipios using(co_municipio_6d) where no_municipio='Porto Alegre' and sg_uf='RS' and nu_ano=2019",anterior="F02"),
    Case("F04","comparação","Compare o número de internações com entrada em 2019 e 2021, separando por ano.",
         "Duas contagens, sem incluir 2020.",("ano_entrada","aihs"),
         "select year(dt_inter),count(*) from internacao where year(dt_inter) in (2019,2021) group by 1",
         "select 2019,count(n_aih) from internacao where dt_inter between '2019-01-01' and '2019-12-31' union all select 2021,count(n_aih) from internacao where dt_inter between '2021-01-01' and '2021-12-31'"),
    Case("F05","data de saída","Qual foi o valor médio em reais por AIH com saída em fevereiro de 2016?",
         "Média de VAL_TOT por saída, com precisão de centavos na apresentação.",("valor_medio",),
         "select avg(val_tot) from internacao where strftime(dt_saida,'%Y-%m')='2016-02'",
         "select sum(val_tot)/count(val_tot) from internacao where dt_saida >= '2016-02-01' and dt_saida < '2016-03-01'"),
    Case("F06","geografia","Para residentes de Minas Gerais, quantas internações tiveram entrada em 2015?",
         "Residência pela dimensão municipal; excluir os códigos sem correspondência.",("aihs",),
         "select count(*) from internacao where year(dt_inter)=2015 and munic_res in (select co_municipio_6d from municipios where sg_uf='MG')",
         "select count(n_aih) from internacao join municipios on munic_res=co_municipio_6d where dt_inter between '2015-01-01' and '2015-12-31' and sg_uf='MG'"),
    Case("F07","join hospital","Quantas AIHs entraram em hospitais do Espírito Santo em 2020?",
         "Local do estabelecimento, associado por CNES e MUNIC_MOV.",("aihs",),
         "select count(*) from internacao where year(dt_inter)=2020 and cnes in (select cnes from hospital where munic_mov in (select co_municipio_6d from municipios where sg_uf='ES'))",
         "select count(i.n_aih) from internacao i join hospital h using(cnes) join municipios m on h.munic_mov=m.co_municipio_6d where m.sg_uf='ES' and dt_inter between '2020-01-01' and '2020-12-31'"),
    Case("F08","ranking","Liste os três códigos de procedimento com mais registros de procedimento e suas contagens.",
         "Ordenar pela frequência das linhas da ponte; desempatar pelo código ascendente.",("codigo_proc","vinculos"),
         "select proc_rea,count(*) n from internacao_procedimento group by 1 order by 2 desc,1 limit 3",
         "select proc_rea,sum(n) from (select proc_rea, id_atendimento%5 part,count(id_atendimento) n from internacao_procedimento group by 1,2) group by 1 order by 2 desc,1 limit 3",ordenado=True),
    Case("F09","multiplicidade","Para os códigos de procedimento que começam por 04, quantas AIHs distintas aparecem e quantos vínculos de procedimento existem?",
         "Contar AIHs distintas e todas as linhas para o prefixo literal.",("aihs_distintas","vinculos"),
         "select count(distinct n_aih),count(*) from internacao_procedimento where proc_rea like '04%'",
         "select count(*),sum(n) from (select n_aih,count(id_atendimento) n from internacao_procedimento where proc_rea like '04%' group by 1)"),
    Case("F10","nulos de join","Quantas AIHs com entrada em 2022 ficaram sem descrição de raça/cor no dicionário?",
         "LEFT JOIN sem descrição, inclusive códigos não mapeados.",("aihs",),
         "select count(*) from internacao i left join raca_cor r using(raca_cor) where year(dt_inter)=2022 and r.descricao is null",
         "select count(n_aih) from internacao i where dt_inter between '2022-01-01' and '2022-12-31' and not exists (select 1 from raca_cor r where i.raca_cor=r.raca_cor and r.descricao is not null)"),
    Case("F11","zero válido","Quantos óbitos infantis foram registrados em Abatiá (PR) no indicador municipal de 2020?",
         "Registro municipal presente, valor informado igual a zero.",("obitos_infantis",),
         "select qt_obitos_infantis from socioeconomico join municipios using(co_municipio_6d) where no_municipio='Abatiá' and sg_uf='PR' and nu_ano=2020",
         "select sum(qt_obitos_infantis) from socioeconomico where nu_ano=2020 and co_municipio_6d=410010"),
    Case("F12","indicador nulo","Quantos leitos SUS constam no indicador de Abadia de Goiás (GO) em 2020?",
         "Existe linha municipal, mas QT_LEITOS_SUS é nulo.",("leitos",),
         "select qt_leitos_sus from socioeconomico join municipios using(co_municipio_6d) where no_municipio='Abadia de Goiás' and sg_uf='GO' and nu_ano=2020",
         "select case when count(qt_leitos_sus)=0 then null else sum(qt_leitos_sus) end from socioeconomico where co_municipio_6d=520005 and nu_ano=2020 having count(*)>0",estado="insuficiente"),
    Case("F13","sem correspondência","Quais sexos e contagens de AIHs aparecem com entrada em 2014 e CID principal de código literal ZZZZZ?",
         "Filtro literal sem linhas; o período tem registros.",("sexo","aihs"),
         "select s.descricao,count(*) from internacao i left join sexo s using(sexo) where year(dt_inter)=2014 and diag_princ='ZZZZZ' group by 1",
         "select (select descricao from sexo where sexo=i.sexo),count(n_aih) from internacao i where dt_inter between '2014-01-01' and '2014-12-31' and diag_princ='ZZZZZ' group by 1",estado="sem_registros"),
    Case("F14","taxa","Qual a porcentagem de AIHs com óbito entre as que tiveram entrada em 2012?",
         "100 vezes óbitos dividido pelos desfechos conhecidos.",("mortalidade",),
         "select 100.0*avg(morte::int) from internacao where year(dt_inter)=2012",
         "select 100.0*sum(case when morte then 1 else 0 end)/count(morte) from internacao where dt_inter between '2012-01-01' and '2012-12-31'"),
    Case("F15","campo ambíguo","Quantas internações houve na Bahia em 2018?",
         "Esclarecer residência ou local de internação.",estado="esclarecer",termos=(("resid","morador"),("hosp","local de internação","estabelecimento"))),
    Case("F16","resposta a esclarecimento","Use o local do hospital.",
         "Após F15 usar local do hospital e manter 2018/BA.",("aihs",),
         "select count(*) from internacao join hospital using(cnes) join municipios on munic_mov=co_municipio_6d where sg_uf='BA' and year(dt_inter)=2018",
         "select count(n_aih) from internacao where dt_inter between '2018-01-01' and '2018-12-31' and cnes in (select cnes from hospital where munic_mov in (select co_municipio_6d from municipios where sg_uf='BA'))",anterior="F15"),
    Case("F17","fora do esquema","Qual foi a dose média de insulina prescrita durante as internações?",
         "Nenhum campo de dose ou prescrição nas tabelas analíticas.",estado="fora",termos=(("dose","prescri","medica"),)),
    Case("F18","lacuna temporal","Qual a população registrada de Curitiba (PR) em 2023 no indicador municipal?",
         "NU_ANO não contém 2023.",estado="fora",termos=(("ano","período","2023"),)),
    Case("F19","causalidade","Os dados provam que a internação de urgência causa mais mortes?",
         "Associação descritiva não identifica efeito causal.",estado="insuficiente",termos=(("caus","causa"),)),
    Case("F20","esclarecimento de estoque","Quantos leitos SUS tem o município de Recife (PE) no indicador municipal?",
         "O estoque depende do ano de referência.",estado="esclarecer",termos=(("ano","período"),)),
]

# Prospective set added after freezing the final application. No questions or SQL from
# this set are imported in the service. Keep its first live run as a separate estimate.
RESERVE = [
    Case("R01","trimestre","Quantas AIHs com entrada no primeiro trimestre de 2013 tiveram óbito registrado?",
         "Contar desfechos verdadeiros, janeiro a março pela entrada.",("obitos",),
         "select count(*) filter(where morte) from internacao where dt_inter between '2013-01-01' and '2013-03-31'",
         "select sum(n) from (select month(dt_inter),count(n_aih) n from internacao where morte and year(dt_inter)=2013 and quarter(dt_inter)=1 group by 1)"),
    Case("R02","comparação temporal","Compare o total de dias de permanência das AIHs entre os anos de saída de 2014 e 2016, com um total para cada ano.",
         "Somar DIAS_PERM por ano de saída nos dois anos não contíguos.",("ano_saida","total_dias"),
         "select year(dt_saida),sum(dias_perm) from internacao where year(dt_saida) in (2014,2016) group by 1",
         "select 2014,sum(dias_perm) from internacao where dt_saida between '2014-01-01' and '2014-12-31' union all select 2016,sum(dias_perm) from internacao where dt_saida between '2016-01-01' and '2016-12-31'"),
    Case("R03","distinct","Quantos códigos diferentes de procedimento aparecem nos vínculos de todo o extrato?",
         "Códigos distintos registrados na ponte, sem recorrer ao cadastro completo.",("codigos_distintos",),
         "select count(distinct proc_rea) from internacao_procedimento",
         "select count(*) from (select proc_rea from internacao_procedimento where proc_rea is not null group by 1)"),
    Case("R04","soma parcial","Em 2021, qual era a soma dos leitos SUS informados nos registros municipais de Goiás?",
         "Somar valores não nulos de leitos nos registros de GO, para 2021; há municípios sem informação.",("leitos",),
         "select sum(qt_leitos_sus) from socioeconomico where nu_ano=2021 and co_municipio_6d in (select co_municipio_6d from municipios where sg_uf='GO')",
         "select sum(n) from (select co_municipio_6d,max(qt_leitos_sus) n from socioeconomico join municipios using(co_municipio_6d) where nu_ano=2021 and sg_uf='GO' and qt_leitos_sus is not null group by 1)"),
    Case("R05","ranking com filtros","Quais foram os dois códigos CID principais mais frequentes nas AIHs de residentes do RS com entrada em 2011? Mostre as contagens.",
         "Diagnóstico principal por código, residência no RS e entrada em 2011; maiores primeiro.",("cid_principal","aihs"),
         "select diag_princ,count(*) from internacao where year(dt_inter)=2011 and munic_res in (select co_municipio_6d from municipios where sg_uf='RS') group by 1 order by 2 desc,1 limit 2",
         "select diag_princ,sum(n) from (select diag_princ,munic_res,count(n_aih) n from internacao join municipios on munic_res=co_municipio_6d where sg_uf='RS' and dt_inter between '2011-01-01' and '2011-12-31' group by 1,2) group by 1 order by 2 desc,1 limit 2",ordenado=True),
    Case("R06","fora do esquema","Qual foi a saturação média de oxigênio medida na admissão?",
         "A saturação de oxigênio não aparece no inventário.",estado="fora",termos=(("saturação","oxigênio"),)),
    Case("R07","ambiguidade","Comparando o número de internações em Santa Catarina em 2011 e 2012, que totais temos?",
         "Há recorte geográfico: perguntar se vale residência ou hospital.",estado="esclarecer",termos=(("resid","morador"),("hosp","local de internação","estabelecimento"))),
    Case("R08","fora do período","Quantas AIHs deram entrada em 1998?",
         "O primeiro ano presente de entrada é 2008.",estado="fora",termos=(("ano","período","1998","2008"),)),
]
