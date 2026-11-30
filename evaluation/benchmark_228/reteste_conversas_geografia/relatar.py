"""Aggregate the SQL checks and the reviewed user-facing decisions."""
import csv
import re
from collections import Counter
from statistics import median, quantiles
import sys
from pathlib import Path
folder=Path(__file__).resolve().parent
baseline=folder.parent/'conversas_ineditas_32'
sys.path.insert(0,str(baseline))
from preparar import read

def export(path, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

dialogs=read(baseline/'gabarito.json')
reviews=read(folder/'revisao.json')
scores=[]
metrics=[]
for system in ('agent_datasus','text-to-sql-chatbot'):
    agent_rows=[]
    for c,case in dialogs.items():
        records=read(folder/'execucoes'/system/(c+'.json'))
        for i,(item,r) in enumerate(zip(case['turnos'],records,strict=True),1):
            key=f'{c}.{i}'
            result=r.get('result') or {}
            rows=result.get('linhas',result.get('rows'))
            review=reviews[system].get(key,{})
            if item['action']=='responder':
                wanted=item['valor']
                answer=r['answer']
                nums=[int(s.replace('.','').replace(' ','')) for s in re.findall(r'(?<!\d)(?:\d{1,3}(?:[. ]\d{3})+|\d+)(?!\d)',answer)]
                correct=rows==[[wanted]] and wanted in nums
                if 'correto' in review: correct=review['correto']
            else:
                correct=review['correto']
            agent_rows.append(dict(agente=system,conversa=c,turno=i,acao_esperada=item['action'],pergunta=item['question'],esperado=item.get('valor',item.get('criterio')),
                correto=correct,estado=r['state'],segundos=r['seconds'],resposta=r['answer'],observacao=review.get('nota','')))
    scores+=agent_rows
    def hits(group): return sum(r['correto'] for r in group)
    follow=[r for r in agent_rows if r['turno']>1]
    nums=[r for r in agent_rows if r['acao_esperada']=='responder']
    times=[r['segundos'] for r in agent_rows]
    ft=[r['segundos'] for r in follow]
    metrics.append(dict(agente=system,turnos=32,acertos=hits(agent_rows),numericas=hits(nums),recusas_corretas=hits(r for r in agent_rows if r['acao_esperada']=='recusar'),
        recusas_indevidas=sum(r['estado'] in ('refused','fora','insuficiente') for r in agent_rows if r['acao_esperada']!='recusar'),
        ambiguidades=hits(r for r in agent_rows if r['acao_esperada']=='esclarecer'),seguimentos=hits(follow),seguimentos_numericos=hits(r for r in follow if r['acao_esperada']=='responder'),
        conversas_integralmente_corretas=sum(all(r['correto'] for r in agent_rows if r['conversa']==c) for c in dialogs),
        p50_s=median(times),p95_s=quantiles(times,n=100,method='inclusive')[94],seguimento_p50_s=median(ft),seguimento_p95_s=quantiles(ft,n=100,method='inclusive')[94],acertos_ate_8s=hits(r for r in agent_rows if r['segundos']<=8)))
export(folder/'por_turno.csv',scores)
export(folder/'metricas.csv',metrics)
print(metrics)
