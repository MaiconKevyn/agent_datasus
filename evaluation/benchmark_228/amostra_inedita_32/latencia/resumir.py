"""Compara o tempo até o texto final e separa o tempo dos estágios no perfil complementar."""
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parent
sample = root.parent
read = lambda path: json.loads(path.read_text())
attempts = {p.name: {f.stem: read(f) for f in p.glob("*.json")}
            for p in (sample/"attempts").iterdir()}
correct = {s:{k for k in rows if read(sample/"scores"/s/(k+".json"))["label"]=="Correct"}
           for s,rows in attempts.items()}
common = set.intersection(*correct.values())
both = correct["text-to-sql-chatbot"] & correct["agent_datasus"]


def stats(values):
    values=sorted(values)
    if not values:
        return None
    pos=(len(values)-1)*.95
    p95=values[math.floor(pos)]*(1-pos%1)+values[math.ceil(pos)]*(pos%1)
    return dict(n=len(values),media=round(mean(values),3),p50=round(median(values),3),p95=round(p95,3))


summary = {"historico":{}, "ids_corretas_comuns":sorted(common)}
for s,rows in attempts.items():
    report={}
    for name,keys in [("todas",rows),("corretas_proprias",correct[s]),("corretas_quatro",common),
                      ("corretas_datasus_e_text",both),("recusas",[k for k,r in rows.items() if r["kind"]=="unanswered"])]:
        report[name] = stats([rows[k]["latency"] for k in keys])
    report["processo_inteiro"]=stats([r["wall_seconds"] for r in rows.values()])
    report["chamadas"]=dict(Counter(len(r["calls"] or []) for r in rows.values()))
    report["corretas_ate_s"]={soma:sum(rows[k]["latency"]<=soma for k in correct[s]) for soma in (5,8,10)}
    report["chamadas_nas_recusas"]=dict(Counter(len(r["calls"] or []) for r in rows.values() if r["kind"]=="unanswered"))
    if s=="text-to-sql-chatbot":
        report["sql_s"]=stats([r["sql_seconds"] for r in rows.values()])
        report["tentativas_sql"]=dict(Counter(r["attempts"] for r in rows.values()))
        report["fracao_tempo_sql"]=sum(r["sql_seconds"] for r in rows.values())/sum(r["latency"] for r in rows.values())
        report["primeiro_prompt_cache"]=sum(r["calls"][0]["usage"]["prompt_tokens_details"]["cached_tokens"] for r in rows.values())/sum(r["calls"][0]["usage"]["prompt_tokens"] for r in rows.values())
    summary["historico"][s]=report
for name,keys in [("mesmas_17",both),("mesmas_15",common)]:
    d=attempts["agent_datasus"]; t=attempts["text-to-sql-chatbot"]
    diff=[t[k]["latency"]-d[k]["latency"] for k in keys]
    summary[name]={"n":len(keys),"datasus_mais_rapido":sum(x>0 for x in diff),"diferenca_pareada_s":stats(diff)}
profile=root/"perfil_text_to_sql.json"
if profile.exists():
    rows=read(profile)
    assert len(rows)==32 and all(r["kind"]=="answered" for r in rows)
    times=[dict(total=r["latency"], catalogo=r["stages"]["link_values"],geracao=r["stages"]["generate_sql"],
                reparo=r["stages"].get("repair_sql",0),sql_e_validacao=r["stages"]["_execute_with_repair"]-r["stages"].get("repair_sql",0),
                redacao=r["stages"]["synthesize"]) for r in rows]
    summary["perfil"]={stage:{**stats([r[stage] for r in times]), "fracao":sum(r[stage] for r in times)/sum(r["total"] for r in times)} for stage in times[0]}
    summary["tentativas_sql_perfil"]=dict(Counter(r["attempts"] for r in rows))
    scalar={g["id"] for g in read(sample/"amostra.json")["items"] if len(g["expected"]["rows"])==len(g["expected"]["columns"])==1}
    summary["candidatos_escalares"]=dict(n=len(scalar),redacao_media_s=mean(r["stages"]["synthesize"] for r in rows if r["id"] in scalar),
                                       economia_teto_media_32_s=sum(r["stages"]["synthesize"] for r in rows if r["id"] in scalar)/len(rows))
(root/"tempos.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
for s,r in summary["historico"].items():
    print(s, {k:r[k] for k in ["todas","corretas_quatro","corretas_proprias","corretas_datasus_e_text","recusas","chamadas","sql_s","fracao_tempo_sql","primeiro_prompt_cache"] if k in r})
print({k:r for k,r in summary.items() if k not in ["historico","ids_corretas_comuns"]})
