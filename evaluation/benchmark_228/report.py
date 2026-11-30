import csv
import itertools
import math
import statistics as st
from collections import Counter,defaultdict
from common import *
from run import SYSTEMS

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def percentile(xs,p):
    ordered=sorted(xs);i=(len(xs)-1)*p
    return ordered[math.floor(i)]+(ordered[math.ceil(i)]-ordered[math.floor(i)])*(i%1)

def usage(calls):
    if calls is None or any(not c.get('usage') for c in calls):return (None,None,None,None)
    inputs=outputs=0;cost=0
    for c in calls:
        assert c['model']==c['served_model']==MODEL
        u=c['usage']
        i=u.get('input_tokens',u.get('prompt_tokens'));o=u.get('output_tokens',u.get('completion_tokens'))
        d=u.get('input_tokens_details') or u.get('prompt_tokens_details') or {}
        cached=d.get('cached_tokens',0);writes=d.get('cache_write_tokens',0)
        long=(d.get('cache_write_tokens_details') or {}).get('ttl_12h_tokens',0)
        assert i>=cached+writes and writes>=long
        cost+=((i-cached-writes)*0.1+cached*0.01+(writes-long)*0.125+long*0.25+o*0.5)/1e6
        inputs+=i;outputs+=o
    return inputs,outputs,inputs+outputs,cost

def avg(xs):
    v=[x for x in xs if x is not None]
    return st.mean(v) if v else None

def corr(xs,ys):return st.correlation(xs,ys) if len(set(xs))>1 and len(set(ys))>1 else None

def generate():
    from grounding import main as verify_grounding
    verify_grounding()
    from reconcile_answers import main as reconcile_answers
    reconcile_answers()
    from adjudicate import main as reconcile_results
    reconcile_results()
    sample=read(OUT/'amostra.json')['items']
    rows=[]
    for g in sample:
        for s in SYSTEMS:
            a=read(OUT/'attempts'/s/(g['id']+'.json'));j=read(OUT/'scores'/s/(g['id']+'.json'))
            it,ot,tok,usd=usage(a['calls'])
            observed=usage([c for c in a['calls'] or [] if c.get('usage')])
            rows.append(dict(id=g['id'],agent=s,category=g['category'],difficulty=g['difficulty'],
                question=g['question'],answer=a.get('answer'),sql=a.get('sql'),params=json.dumps(a.get('params'),ensure_ascii=False),
                label=j['label'],correct=int(j['label']=='Correct'),syntax=j['syntax'],execution=j['executed'],
                strict_result=j['exact_result'],result_accuracy=j['result_accuracy'],semantic=j['sql_semantic'],
                complete=j['complete'],faithful=j['faithful'],hallucination=j['hallucination'],cause=j['cause'],reason=j['reason'],grounding_reason=(j.get('grounding_review') or {}).get('reason'),
                latency=a['latency'] if a['latency'] is not None else a['wall_seconds'],cold_wall=a['wall_seconds'],sql_s=a.get('sql_seconds'),
                calls=len(a['calls']) if a['calls'] is not None else None,input_tokens=it,output_tokens=ot,total_tokens=tok,cost_usd=usd,observed_tokens=observed[2],observed_cost_usd=observed[3]))
    write_csv(OUT/'resultados_individuais.csv',rows)
    summaries=[];slices=[];pairs=[];overlap=defaultdict(list);cases={};failure_counts={}
    for s in SYSTEMS:
        rr=[r for r in rows if r['agent']==s]
        n=len(rr);by=Counter(r['label'] for r in rr)
        failure_counts[s]=Counter(r['cause'] for r in rr if not r['correct'])
        times=[r['latency'] for r in rr]
        def mean(k): return avg([r[k] for r in rr])
        known=[r for r in rr if r['calls'] is not None]
        financial=[r for r in rr if r['cost_usd'] is not None]
        summaries.append(dict(agent=s,n=n,sql_execution_success_rate=mean('execution'),sql_result_accuracy=mean('result_accuracy'),
            strict_sql_result_accuracy=mean('strict_result'),answer_accuracy=mean('correct'),semantic_correctness=mean('semantic'),
            answer_completeness=mean('complete'),faithfulness=mean('faithful'),hallucination_rate=mean('hallucination'),
            n_grounding=sum(r['faithful'] is not None for r in rr),n_hallucination=sum(r['hallucination'] is not None for r in rr),partial_answer_rate=by['Partially Correct']/n,
            unanswered_rate=by['Unanswered']/n,error_rate=by['Execution Error']/n,incorrect_rate=by['Incorrect']/n,
            mean_latency=st.mean(times),p50=percentile(times,.5),p90=percentile(times,.9),p95=percentile(times,.95),maximum=max(times),
            mean_cold_wall=mean('cold_wall'),mean_sql_seconds=mean('sql_s'),n_sql_seconds=sum(r['sql_s'] is not None for r in rr),
            mean_llm_calls=mean('calls'),mean_input_tokens=mean('input_tokens'),mean_output_tokens=mean('output_tokens'),
            total_tokens=sum(r['total_tokens'] for r in financial) if len(financial)==n else None,n_token_records=len(financial),
            estimated_cost_per_question_usd=mean('cost_usd'),total_estimated_cost_usd=sum(r['cost_usd'] for r in financial) if len(financial)==n else None,
            observed_total_tokens=sum(r['observed_tokens'] for r in rr),observed_total_cost_usd=sum(r['observed_cost_usd'] for r in rr),
            r_calls_latency=corr([r['calls'] for r in known],[r['latency'] for r in known]),
            r_calls_accuracy=corr([r['calls'] for r in known],[r['correct'] for r in known])))
        cases[s]={r['id'] for r in rr if r['correct']}
        for dimension in ['category','difficulty']:
            for val in sorted({r[dimension] for r in rr}):
                part=[r for r in rr if r[dimension]==val]
                slices.append(dict(agent=s,dimension=dimension,stratum=val,n=len(part),correct=sum(r['correct'] for r in part),
                    answer_accuracy=avg([r['correct'] for r in part]),sql_result_accuracy=avg([r['result_accuracy'] for r in part]),mean_latency=avg([r['latency'] for r in part])))
    for g in sample:
        wins=[s for s in SYSTEMS if g['id'] in cases[s]]
        key='todos' if len(wins)==4 else 'nenhum' if not wins else 'apenas '+wins[0] if len(wins)==1 else ' + '.join(wins)
        overlap[key].append(g['id'])
    for a,b in itertools.combinations(SYSTEMS,2):
        aw=len(cases[a]-cases[b]);bw=len(cases[b]-cases[a]);d=aw+bw
        p=min(1,2*sum(math.comb(d,k) for k in range(min(aw,bw)+1))/2**d) if d else 1
        pairs.append(dict(agent_a=a,agent_b=b,both=len(cases[a]&cases[b]),only_a=aw,only_b=bw,
            neither=len(sample)-len(cases[a]|cases[b]),difference_pp=100*(aw-bw)/len(sample),mcnemar_exact_p=p))
    write_csv(OUT/'metricas.csv',summaries);write_csv(OUT/'estratos.csv',slices);write_csv(OUT/'pares.csv',pairs)
    dump(OUT/'sobreposicao.json',overlap);dump(OUT/'causas.json',failure_counts)
    return summaries

if __name__=='__main__': generate()

