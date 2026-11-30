import json, math, re, subprocess, unicodedata
from collections import Counter
from pathlib import Path
from validar import folder,items,dump
from common import PROJECTS

def norm(t):
    t=unicodedata.normalize('NFKD',t.lower()).encode('ascii','ignore').decode()
    return ' '.join(re.findall('[a-z0-9]+',t))

def concepts(t):
    stop=set('a o de do da as os um uma dos das por para em no na e com que quantas quantos qual quais informe considere foi entre das se nas nos as sql select from where and as or by the in on is not val um cada sem uma anos ai das foram total ai hs aihs numero usando sendo order group having date month year count n os'.split())
    return {w.rstrip('s') for w in norm(t).split() if w not in stop and not w.isdigit() and len(w)>1}

def walk(x,source):
    if isinstance(x,dict):
        q=next((x[k] for k in ('question','pergunta','question_pt') if isinstance(x.get(k),str)),None)
        sql=next((x[k] for k in ('sql','query','sql_esperado','sql_referencia') if isinstance(x.get(k),str)),'')
        if q:
            record=prior.setdefault(norm(q),dict(pergunta=q,sqls=set(),fontes=set()))
            record['sqls'].add(sql);record['fontes'].add(source)
        for val in x.values():
            if isinstance(val,(list,dict)): walk(val,source)
    elif isinstance(x,list):
        for v in x: walk(v,source)
prior={}
bench=folder.parent/'benchmark_228'
paths=set(bench.rglob('amostra.json'))|set(bench.rglob('gabarito.json'))|set(bench.glob('results/inputs/*.json'))|set(bench.glob('results/inputs/*.jsonl'))|set(folder.parent.glob('*.json'))|{bench/'results/ground_truth_revisado.json',PROJECTS/'text-to-sql-chatbot/eval/ground_truth_228.json'}
for p in sorted(paths):
    x=[json.loads(l) for l in p.read_text().splitlines() if l] if p.suffix=='.jsonl' else json.loads(p.read_text())
    walk(x,str(p.relative_to(PROJECTS)))
orig=PROJECTS/'text-to-sql-chatbot'
for p in (orig/'eval/ground_truth.yaml',orig/'knowledge/sihrd9.yaml'):
    loaded=subprocess.check_output([str(orig/'.venv/bin/python'),'-c',"import sys,yaml,json; print(json.dumps(yaml.safe_load(sys.stdin),default=str))"],input=p.read_text(),text=True)
    walk(json.loads(loaded),str(p.relative_to(PROJECTS)))
for p in bench.glob('*/attempts/*/*.json'):
    a=json.loads(p.read_text())
    if isinstance(a.get('question'),str):walk({'question':a['question']},'tentativas históricas')
qs=items()
def signatures(q,additional=''):
    return concepts(q),concepts(additional)
docs=[signatures(r['pergunta'],' '.join(r['sqls'])) for r in prior.values()]
df=Counter(t for a,b in docs for t in a|b)
def jac(a,b):
    def w(t):return 1+math.log((1+len(docs))/(1+df[t]))
    return sum(w(t) for t in a&b)/max(1,sum(w(t) for t in a|b))
near=[]
for q in qs:
    a,b=signatures(q['pergunta'],q['sql_esperado'])
    assert norm(q['pergunta']) not in prior
    ranks=sorted(((max(jac(a,x),jac(b,y)*0.85),r) for (x,y),r in zip(docs,prior.values())),key=lambda x:-x[0])
    near.append(dict(id=q['id'],pergunta=q['pergunta'],vizinhas=[dict(similaridade=round(s,4),pergunta=r['pergunta']) for s,r in ranks[:5]]))
    print(q['id'],near[-1]['vizinhas'][0]['pergunta'],flush=True)
dump(folder/'exposicao.json',dict(perguntas_anteriores_distintas=len(prior),origens=[str(p.relative_to(PROJECTS)) for p in sorted(paths)],iguais=0,vizinhas=near))
