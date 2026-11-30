"""Compare one browser run to the frozen dialog oracles and the earlier local run."""
import csv
import json
import re
from pathlib import Path
from statistics import median, quantiles

folder = Path(__file__).resolve().parent
gold = json.loads((folder.parent / "conversas_novas_geografia/gabarito.json").read_text())
old = json.loads((folder.parent / "piloto_app/resumo.json").read_text())
baseline = {(r["conversa"], r["turno"]): r for r in old["turnos"]}
review = json.loads((folder / "revisao.json").read_text())
rows = []
for dialog, case in gold.items():
    records = json.loads((folder / (dialog + ".json")).read_text())
    for i, (expected, actual) in enumerate(zip(case['turnos'], records, strict=True),1):
        assert actual['question'] == expected['question']
        reference = expected['action']
        if reference == "responder":
            values = (actual['result'] or {}).get('linhas', [])
            numbers = [int(n.replace(".", "")) for n in re.findall(r'(?<!\d)(?:\d{1,3}(?:\.\d{3})+|\d+)(?!\d)', actual['answer'])]
            ok = actual['state']=='respondido' and values==[[expected['valor']]] and expected['valor'] in numbers
        elif reference == "esclarecer":
            ok = (actual['state']=='esclarecer' and not actual['result']
                  and actual['options']==['Local de residência','Local do hospital'] and review[f'{dialog}.{i}'])
        else:
            ok = actual['state']=='fora' and not actual['result'] and review[f'{dialog}.{i}']
        before = baseline[dialog, i]
        rows.append(dict(conversa=dialog,turno=i,pergunta=expected['question'],esperado=reference,
                         observado=actual['state'],correto=ok,local_s=before['segundos'],clone_s=actual['seconds'],
                         servidor_s=actual['metrics']['total_ms']/1000,resposta=actual['answer']))
assert len(rows)==32
def latency(key):
    times=[r[key] for r in rows]
    return {'p50':median(times),'p95':quantiles(times,n=100,method='inclusive')[94]}
metrics=dict(turnos_corretos=sum(r['correto'] for r in rows),
             conversas_corretas=sum(all(r['correto'] for r in rows if r['conversa']==d) for d in gold),
             seguimentos_corretos=sum(r['correto'] for r in rows if r['turno']>1),
             acertos_ate_8s=sum(r['correto'] and r['clone_s']<=8 for r in rows),
             corretos_por_acao={a:sum(r['esperado']==a and r['correto'] for r in rows) for a in ['responder','esclarecer','recusar']},
             navegador_clone=latency('clone_s'),navegador_local=latency('local_s'),servidor_clone=latency('servidor_s'))
metrics['delta_segundos']={k:metrics['navegador_clone'][k]-v for k,v in metrics['navegador_local'].items()}
(folder/'resumo.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
with (folder/'por_turno.csv').open('w',encoding='utf-8-sig',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
print(json.dumps(metrics,ensure_ascii=False))
