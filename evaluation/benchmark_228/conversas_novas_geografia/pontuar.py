"""Reconcile the displayed values, SQL rows, and the turn-by-turn semantic review."""
import csv
import json
import re
from statistics import median, quantiles
from pathlib import Path

folder=Path(__file__).resolve().parent
def read(name): return json.loads((folder/name).read_text())
def export(name,rows):
    with (folder/name).open("w",encoding="utf-8-sig",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

gold=read('gabarito.json')
review=read('revisao.json')
scores=[]
summary=[]
for agent in ['text-to-sql-chatbot','agent_datasus']:
    scored=[]
    for dialog,case in gold.items():
        observed=read(Path('execucoes')/agent/(dialog+'.json'))
        for i,(t,r) in enumerate(zip(case['turnos'],observed,strict=True),1):
            key=f'{dialog}.{i}'
            assert r['question']==t['question']
            verdict=review[agent].get(key,{})
            action=t['action']
            if action=='responder':
                result=r.get('result') or {}
                values=result.get('linhas',result.get('rows'))
                numbers=[int(x.replace('.','').replace(' ','')) for x in re.findall(r'(?<!\d)(?:\d{1,3}(?:[. ]\d{3})+|\d+)(?!\d)',r['answer'])]
                column=verdict.get('coluna_medida')
                if column is not None and values:
                    values=[[row[column]] for row in values]
                ok=(values==[[t['valor']]] and t['valor'] in numbers and not verdict.get('erro_semantico'))
            else:
                ok=verdict['correto']
            actual=verdict.get('acao',{'esclarecer':'esclarecer','refused':'recusar','fora':'recusar','insuficiente':'recusar','respondido':'responder','answered':'responder'}.get(r['state'],'erro'))
            scored.append(dict(agente=agent,conversa=dialog,turno=i,pergunta=t['question'],geografia=t['geografia'],esperado=action,observado=actual,
                correto=bool(ok),segundos=r['seconds'],valor_esperado=t.get('valor'),resposta=r['answer'],nota=verdict.get('nota','')))
    def count(**kw): return sum(all(r[k]==v for k,v in kw.items()) for r in scored)
    times=[r['segundos'] for r in scored]
    summary.append(dict(agente=agent,acertos=count(correto=True),respostas_numericas=count(esperado='responder',correto=True),
        seguimentos_corretos=sum(r['correto'] for r in scored if r['turno']>1),conversas_corretas=sum(all(r['correto'] for r in scored if r['conversa']==c) for c in gold),
        recusas=count(observado='recusar'),recusas_corretas=count(esperado='recusar',correto=True,observado='recusar'),
        recusas_indevidas=sum(r['observado']=='recusar' and r['esperado']!='recusar' for r in scored),
        ambiguidades_tratadas=count(esperado='esclarecer',correto=True),
        esclarecimentos_indevidos=sum(r['observado']=='esclarecer' and r['esperado']!='esclarecer' for r in scored),
        p50_s=median(times),p95_s=quantiles(times,n=100,method='inclusive')[94],acertos_ate_8s=sum(r['correto'] and r['segundos']<=8 for r in scored)))
    scores.extend(scored)
export('por_turno.csv',scores)
export('metricas.csv',summary)
print(*summary,sep='\n')
