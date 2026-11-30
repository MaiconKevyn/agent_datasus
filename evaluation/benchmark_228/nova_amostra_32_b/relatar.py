"""Métricas no conjunto congelado; o tempo inclui recusas e falhas."""
import csv
import json
from collections import Counter
from math import comb
from pathlib import Path
from statistics import median, quantiles

root = Path(__file__).resolve().parent
agents = ["agent_datasus","text-to-sql-chatbot"]

def load(path):
    return json.loads(path.read_text())

def save(name, rows):
    with (root/name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

def evaluate():
    assert "64 tentativas e pareceres completos" in (root/"execucao.log").read_text()
    records = []
    for g in load(root/"amostra.json")["items"]:
        for system in agents:
            name = g["id"] + ".json"
            a = load(root/"attempts"/system/name)
            s = load(root/"scores"/system/name)
            assert a["question"] == g["question"]
            latency = a["latency"] if a["latency"] is not None else a["wall_seconds"]
            correct = s["label"] == "Correct"
            records.append(dict(id=g["id"],agente=system,categoria=g["category"],pergunta=g["question"],
                                classe=s["label"],correta=correct,recusa=a.get("state") in ("fora","insuficiente","refused"),
                                esclarecimento=a.get("state") in ("esclarecer","clarification","needs_clarification"),
                                sem_resposta=s["label"]=="Unanswered",erro=s["label"]=="Execution Error",
                                estado=a.get("state"),segundos=latency,tempo_pelo_processo=a["latency"] is None,
                                correta_ate_8s=correct and latency<=8,sql_equivalente=s["result_accuracy"],
                                resposta=a["answer"],sql=a.get("sql"),parametros=json.dumps(a.get("params"),ensure_ascii=False),
                                justificativa=s["reason"]))
    assert len(records)==64
    save("comparacao_por_pergunta.csv",records)
    metrics=[]
    for system in agents:
        rr = [r for r in records if r["agente"]==system]
        ts = [r["segundos"] for r in rr]
        labels=Counter(r["classe"] for r in rr)
        metrics.append(dict(agente=system,perguntas=len(rr),acertos=labels["Correct"],acuracia=labels["Correct"]/len(rr),
                            recusas=sum(r["recusa"] for r in rr),esclarecimentos=sum(r["esclarecimento"] for r in rr),
                            sem_resposta=labels["Unanswered"],parciais=labels["Partially Correct"],
                            incorretas=labels["Incorrect"],erros=labels["Execution Error"],p50_s=median(ts),
                            p95_s=quantiles(ts,n=100,method="inclusive")[94],acertos_ate_8s=sum(r["correta_ate_8s"] for r in rr)))
    save("metricas.csv",metrics)
    a,b=[{r["id"] for r in records if r["agente"]==s and r["correta"]} for s in agents]
    wins,losses=len(a-b),len(b-a)
    p=min(1,2*sum(comb(wins+losses,i) for i in range(min(wins,losses)+1))/2**(wins+losses))
    pairs=dict(ambos=len(a&b),so_agent_datasus=sorted(a-b),so_text_to_sql=sorted(b-a),
               nenhum=32-len(a|b),p_mcnemar_exato=p)
    out=dict(metricas=metrics,pareamento=pairs)
    (root/"resumo.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))

if __name__=="__main__":
    evaluate()
