"""Grade displayed answers separately from executed result sets and SQL intent."""
from collections import Counter
from decimal import Decimal,InvalidOperation
from statistics import median,quantiles
from pathlib import Path
import csv,json,hashlib,re

folder=Path(__file__).resolve().parent
agents=('agent_datasus','text-to-sql-chatbot')
def read(p):return json.loads(p.read_text())
def write_csv(name,rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def same_cell(a,b):
    if isinstance(b,(float,int)) and not isinstance(a,bool):
        try:return abs(Decimal(str(a))-Decimal(str(b)))<=Decimal('0.0000005')
        except (InvalidOperation,TypeError):return False
    return str(a).strip().casefold()==str(b).strip().casefold()
def eq(rows,reference):
    return isinstance(rows,list) and len(rows)==len(reference) and all(len(row)==len(ref) and all(same_cell(a,b) for a,b in zip(row,ref)) for row,ref in zip(rows,reference))
def metrics(rows):
    times=[r['segundos'] for r in rows]
    return dict(n=len(rows),respostas_corretas=sum(r['resposta_correta'] for r in rows),resultado_sql_equivalente=sum(r['resultado_equivalente'] for r in rows),sql_semantico=sum(r['sql_semantico'] for r in rows),recusas=sum(r['classe']=='recusa' for r in rows),esclarecimentos=sum(r['classe']=='esclarecimento' for r in rows),erros_tecnicos=sum(r['classe']=='erro' for r in rows),respostas_erradas=sum(r['classe']=='incorreta' for r in rows),p50=median(times),p95=quantiles(times,n=100,method='inclusive')[94],acertos_ate_8s=sum(r['resposta_correta'] and r['segundos']<=8 for r in rows))
if __name__=='__main__':
    gold=read(folder/'ground_truth.json');review=read(folder/'revisao.json')
    assert hashlib.sha256((folder/'ground_truth.json').read_bytes()).hexdigest()==read(folder/'congelamento.json')['sha256_ground_truth']
    detail=[];summary=[]
    for agent in agents:
        rows=[]
        for t in gold:
            r=read(folder/'execucoes'/agent/(t['id']+'.json'));assert t['pergunta']==r['pergunta']
            j=review[agent][t['id']]
            computed=eq(r['rows'],t['linhas'])
            result=j.get('resultado_equivalente',computed)
            correct=j['resposta_correta']
            semantic=j['sql_semantico']
            assert not correct or r['state'] in ('respondido','answered')
            cat={'fora':'recusa','esclarecer':'esclarecimento','erro':'erro'}.get(r['state'],'correta' if correct else 'incorreta')
            rows.append(dict(agente=agent,id=t['id'],tema=t['tema'],classe=cat,resposta_correta=correct,resultado_equivalente=result,sql_semantico=semantic,segundos=r['segundos'],pergunta=t['pergunta'],esperado=t['resposta_esperada'],resposta=r['answer'],linhas_obtidas=json.dumps(r['rows'],ensure_ascii=False),sql_gerado=r['sql'],nota=j.get('nota','')))
        summary.append(dict(agente=agent,**metrics(rows)));detail+=rows
    write_csv('metricas.csv',summary);write_csv('por_pergunta.csv',detail)
    pairs=Counter((a['resposta_correta'],b['resposta_correta']) for a,b in zip(detail[:50],detail[50:]))
    print(summary);print(pairs)
