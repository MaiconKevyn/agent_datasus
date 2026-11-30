"""Quatro formulações alternativas com referências independentes."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
folder=Path(__file__).resolve().parent
os.environ['BENCH_OUT']=str(folder/'controles')
sys.path.insert(0,str(folder.parent))
from common import connection, read, dump
from run import run

cases=[
 ('acumulado','Liste os anos de alta em ordem decrescente de quantidade de AIHs, mantendo só os anos cujo percentual acumulado chega a no máximo 60%. Mostre ano, número de AIHs e percentual acumulado.',
  'with a as (select year(DT_SAIDA) y,count(*) n from internacao group by 1), b as (select *,100.0*sum(n) over(order by n desc,y rows unbounded preceding)/sum(n) over() pct from a) select * from b where pct<=60 order by n desc,y', ['ano_saida','aihs','percentual_acumulado']),
 ('municipal','Apresente a taxa de internações iniciadas em 2018 por 10 mil habitantes em cada quartil da quantidade de leitos SUS municipal de 2018, pela residência. Inclua quantidade de municípios, internações e população.',
  'with m as (select CO_MUNICIPIO_6D cod, QT_POPULACAO pop,ntile(4) over(order by QT_LEITOS_SUS,CO_MUNICIPIO_6D) q from socioeconomico where NU_ANO=2018 and QT_POPULACAO>0 and QT_LEITOS_SUS is not null), a as (select MUNIC_RES cod,count(*) n from internacao where year(DT_INTER)=2018 group by 1) select q,count(*),sum(coalesce(n,0)),sum(pop),10000.0*sum(coalesce(n,0))/sum(pop) from m left join a using(cod) group by 1 order by 1',['quantil','municipios','aihs','populacao','taxa']),
 ('campos','Em quantas AIHs o valor de serviços profissionais foi diferente do valor de serviços hospitalares?',
  'select count(*) from internacao where VAL_SP <> VAL_SH',['aihs']),
 ('percentil','Entre as AIHs com entrada em 2018, quantas tiveram dias de permanência estritamente abaixo do percentil 75 dos dias de permanência das AIHs desse mesmo ano?',
  'with a as (select DIAS_PERM d from internacao where year(DT_INTER)=2018) select count(*) from a where d<(select quantile_cont(d,.75) from a)',['aihs'])]
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[('agent_datasus',dict(id=k,question=q)) for k,q,_,_ in cases]))
    out={}
    with connection() as c:
        for k,q,sql,cols in cases:
            a=read(folder/'controles/attempts/agent_datasus'/(k+'.json'))
            gold=c.execute(sql).fetchall()
            fields=a.get('columns') or []
            actual=[[r[fields.index(col)] for col in cols] for r in a.get('rows') or []] if set(cols)<=set(fields) else []
            ok=len(actual)==len(gold) and all(all(abs(v-w)<0.005 for v,w in zip(r,g)) for r,g in zip(actual,gold))
            out[k]=dict(pergunta=q,referencia=sql,esperado=gold,obtido=actual,resposta=a['answer'],confere=ok)
    dump(folder/'controles/verificacao.json',out)
    print({k:v['confere'] for k,v in out.items()})
