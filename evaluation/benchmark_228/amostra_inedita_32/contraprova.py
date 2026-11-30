"""Valida os resultados de referência com consultas alternativas, sem ler saídas dos agentes."""
from pathlib import Path
import sys

folder = Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent))
from common import connection, dump, read

checks = [
"""select sum((car_int=2)::int) from internacao where year(dt_inter)=2016 and month(dt_inter)=2""",
"""select sum((idade>=90)::int) from internacao where year(dt_saida)=2019 and quarter(dt_saida)<=2""",
"""select count(*)-count(*) filter(where year(dt_inter)=2017) from internacao where year(dt_saida)=2017""",
"""select ceil(month(dt_inter)/3) as q,sum((car_int=1)::int) from internacao where dt_inter between date '2020-01-01' and date '2020-12-31' group by q order by q""",
"""select sum((diar_acom>2)::int) from internacao where dt_saida>=date '2014-01-01' and dt_saida<date '2015-01-01'""",
"""select round(avg((marca_uti>0)::int)*100,2) from internacao where dt_inter between date '2022-01-01' and date '2022-12-31' and idade>74""",
"""select quantile_cont(dias_perm,0.50) from internacao where dt_saida between date '2018-01-01' and date '2018-12-31' and marca_uti<>0 and car_int=2""",
"""with t as (select year(dt_saida) y,marca_uti>0 u,count(*) n,sum(morte::int) d from internacao where dt_saida between date '2016-01-01' and date '2019-12-31' group by 1,2)
select a.y,round(100.0*a.d/a.n-100.0*b.d/b.n,2) from t a join t b using(y) where a.u and not b.u order by a.y""",
"""select round(sum(val_sp::decimal(18,2))/count(val_sp),2) from internacao where dt_saida between date '2016-01-01' and date '2016-12-31' and complex=3""",
"""select sum(round(val_tot*100)::bigint)/100.0 from internacao where year(dt_saida)=2021 and month(dt_saida)=4""",
"""select count(*)-count(*) filter(where val_uti<>0 or val_uti is null) from internacao where year(dt_saida)=2019 and marca_uti>0""",
"""select round(100*avg(val_sp)/avg(val_tot),2) from internacao where dt_saida between date '2023-01-01' and date '2023-12-31' and car_int=1 having count(val_sp)=count(val_tot)""",
"""select count(*) from internacao join municipios on munic_res=co_municipio_6d where sg_uf='AM' and no_municipio='Manaus' and dt_inter between date '2011-01-01' and date '2011-12-31'""",
"""select count(*) from internacao where year(dt_saida)=2017 and cnes in (select cnes from hospital join municipios on munic_mov=co_municipio_6d where sg_uf='PR' and no_municipio='Curitiba') and munic_res not in (select co_municipio_6d from municipios where sg_uf='PR' and no_municipio='Curitiba')""",
"""with t as (select munic_res,count(*) n from internacao where year(dt_inter)=2022 group by 1) select no_municipio,n from t join municipios on co_municipio_6d=munic_res where sg_uf='PE' order by n desc,munic_res limit 3""",
"""with t as (select cnes,count(*) n from internacao where munic_res in (select co_municipio_6d from municipios where sg_uf='GO') and year(dt_saida)=2020 group by 1) select round(100.0*sum(case when left(munic_mov::varchar,2)='53' then n else 0 end)/sum(n),2) from t join hospital using(cnes)""",
"""select sum((diag_princ='J189')::int) from internacao where dt_saida between date '2017-01-01' and date '2017-12-31'""",
"""select round(sum(dias_perm)/count(dias_perm),2) from internacao where year(dt_inter)=2015 and left(diag_princ,3)='K35'""",
"""select sum(case when nullif(trim(diag_secun),'') is not null and diag_secun not in ('0000',diag_princ) then 1 else 0 end) from internacao where dt_saida between date '2013-01-01' and date '2013-12-31'""",
"""select diag_princ,count(n_aih) n from internacao where dt_saida between date '2020-01-01' and date '2020-12-31' and left(diag_princ,3)='I63' group by 1 qualify row_number() over(order by n desc,diag_princ)<=4 order by n desc,diag_princ""",
"""select count(*) from (select co_municipio_6d from municipios where sg_uf='PI' group by 1)""",
"""select count(*) from (select cnes from hospital where gestao='2' and munic_mov in (select co_municipio_6d from municipios where sg_uf='SC') group by 1)""",
"""select count(*) from (select trim(no_regiao_saude) from municipios where sg_uf='AL' and length(trim(no_regiao_saude))>0 group by 1)""",
"""with t as (select distinct h.cnes,case when left(h.munic_mov::varchar,2)='53' then 'DF' else m.sg_uf end uf from hospital h left join municipios m on m.co_municipio_6d=h.munic_mov) select uf,count(*) n from t where uf is not null group by 1 order by n desc,uf limit 5""",
"""select count(*) from internacao_procedimento where proc_rea='0310010039' and n_aih in (select n_aih from internacao where year(dt_saida)=2012)""",
"""select count(*) from internacao i where year(dt_saida)=2011 and exists (select 1 from internacao_procedimento p where p.n_aih=i.n_aih and p.proc_rea like '04%')""",
"""select count(*) from (select n_aih from internacao_procedimento where n_aih in (select n_aih from internacao where year(dt_inter)=2019) group by 1 having min(id_atendimento)<>max(id_atendimento))""",
"""with ids as (select n_aih from internacao where year(dt_saida)=2015 and cnes in (select cnes from hospital where munic_mov in (select co_municipio_6d from municipios where sg_uf='SE'))) select proc_rea,count(*) n from internacao_procedimento where n_aih in (select n_aih from ids) group by 1 order by n desc,proc_rea limit 3""",
"""select qt_populacao from socioeconomico join municipios using(co_municipio_6d) where nu_ano=2018 and sg_uf='MS' and no_municipio='Campo Grande'""",
"""select sum(qt_leitos_sus) from socioeconomico where nu_ano=2019 and co_municipio_6d in (select co_municipio_6d from municipios where sg_uf='ES')""",
"""with t as (select co_municipio_6d,qt_nascidos_vivos from socioeconomico where nu_ano=2017 and qt_nascidos_vivos is not null and co_municipio_6d in (select co_municipio_6d from municipios where sg_uf='CE') order by qt_nascidos_vivos desc,co_municipio_6d limit 3) select no_municipio,qt_nascidos_vivos from t join municipios using(co_municipio_6d) order by qt_nascidos_vivos desc,co_municipio_6d""",
"""select count(*) from municipios m where m.sg_uf='BA' and exists(select 1 from socioeconomico s where s.co_municipio_6d=m.co_municipio_6d and s.nu_ano=2021 and s.qt_populacao>0 and s.qt_leitos_sus=0)"""
]

if __name__=="__main__":
    items=read(folder/"amostra.json")["items"]
    assert len(items)==len(checks)
    results={}
    with connection() as db:
        for g,sql in zip(items,checks):
            rows=[list(r) for r in db.execute(sql).fetchall()]
            results[g["id"]]=dict(sql=sql,coincide=rows==g["expected"]["rows"],linhas=rows)
    dump(folder/"contraprova.json",results)
    assert all(r["coincide"] for r in results.values()), [k for k,r in results.items() if not r["coincide"]]
    print(len(results),"referências confirmadas")
