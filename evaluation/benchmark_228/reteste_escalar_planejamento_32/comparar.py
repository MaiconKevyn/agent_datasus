"""Comparação pareada com as mesmas definições de acurácia e latência da rodada anterior."""
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median, quantiles

root=Path(__file__).resolve().parent
before=root.parent/"amostra_inedita_32"
agents=("text-to-sql-chatbot","agent_datasus","health-system-chatbot","agent-txt2sql-langgraph")


def read(p):
    return json.loads(p.read_text())


def write(name,rows):
    with (root/name).open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def attempt(folder,s,k):
    a=read(folder/"attempts"/s/(k+".json"))
    v=read(folder/"scores"/s/(k+".json"))
    return dict(classe=v["label"],correta=v["label"]=="Correct",equivalente=v["result_accuracy"],
                recusa=a.get("state") in ("fora","insuficiente","refused"),
                tempo=a["latency"],estado=a.get("state"),chamadas=len(a.get("calls") or []),
                motivo=v["reason"],resposta=a["answer"])


def stats(rows):
    times=[r["tempo"] for r in rows]
    return dict(acertos=sum(r["correta"] for r in rows),recusas=sum(r["recusa"] for r in rows),
                equivalentes=sum(bool(r["equivalente"]) for r in rows),
                p50=round(median(times),3),p95=round(quantiles(times,n=100,method="inclusive")[94],3),
                corretas_ate_8s=sum(r["correta"] and r["tempo"]<=8 for r in rows),
                classes=dict(Counter(r["classe"] for r in rows)),
                chamadas=dict(Counter(r["chamadas"] for r in rows)))


if __name__=="__main__":
    assert "128 tentativas e pareceres completos" in (root/"execucao.log").read_text()
    assert (root/"amostra.json").read_bytes()==(before/"amostra.json").read_bytes()
    questions=read(root/"amostra.json")["items"]
    records=[]; metrics=[]; audit={}
    for s in agents:
        previous={g["id"]:attempt(before,s,g["id"]) for g in questions}
        current={g["id"]:attempt(root,s,g["id"]) for g in questions}
        preserved=[k for k in current if previous[k]["correta"] and current[k]["correta"]]
        audit[s]=dict(recuperadas=[k for k in current if not previous[k]["correta"] and current[k]["correta"]],
                      perdidas=[k for k in current if previous[k]["correta"] and not current[k]["correta"]],
                      recusas_recuperadas=[k for k in current if previous[k]["recusa"] and current[k]["correta"]],
                      preservadas=len(preserved),
                      p50_nos_acertos_preservados_antes=median(previous[k]["tempo"] for k in preserved),
                      p50_nos_acertos_preservados_depois=median(current[k]["tempo"] for k in preserved))
        for g in questions:
            k=g["id"]
            records.append({"agente":s,"id":k,"pergunta":g["question"],
                            **{key+"_antes":v for key,v in previous[k].items()},
                            **{key+"_depois":v for key,v in current[k].items()}})
        for period,rows in (("antes",previous),("depois",current)):
            metrics.append(dict(agente=s,rodada=period,**stats(list(rows.values()))))
    write("por_pergunta.csv",records)
    write("metricas.csv",metrics)
    (root/"resumo.json").write_text(json.dumps(dict(metricas=metrics,transicoes=audit),indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(audit,ensure_ascii=False))
