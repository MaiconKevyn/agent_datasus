"""Agrega os pareceres finais sem remover erros ou recusas do denominador."""
import csv
import json
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path

root=Path(__file__).resolve().parent
systems=["agent_datasus","health-system-chatbot","text-to-sql-chatbot","agent-txt2sql-langgraph"]


def read(p):
    return json.loads(p.read_text())


def save_csv(name, rows):
    with (root/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def exact_p(wins, losses):
    n=wins+losses
    return min(1., 2*sum(comb(n,j) for j in range(min(wins,losses)+1))/(2**n))


def main():
    items=read(root/"amostra.json")["items"]
    assert len(items)==32
    controls=read(root/"contraprova.json")
    assert len(controls)==32 and all(e["coincide"] for e in controls.values())
    dbhash=(root/"banco.sha256").read_text().split()[0]
    assert dbhash in (root.parent/"comparativo_32/database.sha256").read_text()
    assert "128 tentativas e pareceres completos" in (root/"execucao.log").read_text()
    long=[]
    for g in items:
        for s in systems:
            k=g["id"]
            a=read(root/"attempts"/s/(k+".json")); v=read(root/"scores"/s/(k+".json"))
            long.append(dict(id=k,agente=s,categoria=g["category"],pergunta=g["question"],classe=v["label"],
                correta=v["label"]=="Correct",equivalente=bool(v["result_accuracy"]),sql_semantico=v["sql_semantic"],
                sql_executado=v["executed"],comparador_direto=v["exact_result"],sem_resposta=v["label"]=="Unanswered",
                estado_nativo=a.get("state"),tipo_nativo=a["kind"],resposta=a["answer"],sql=a.get("sql"),
                parametros=json.dumps(a.get("params"),ensure_ascii=False),motivo=v["reason"]))
    save_csv("por_pergunta.csv",long)
    table=[]
    cats=[]
    for s in systems:
        part=[r for r in long if r["agente"]==s]
        assert len(part)==32
        labels=Counter(r["classe"] for r in part)
        table.append(dict(agente=s,n=32,corretas=labels["Correct"],parciais=labels["Partially Correct"],
                          incorretas=labels["Incorrect"],sem_resposta=labels["Unanswered"],erros=labels["Execution Error"],
                          recusas_explicitas=sum(r["estado_nativo"] in ("fora","insuficiente","refused") for r in part),
                          esclarecimentos=sum(r["tipo_nativo"]=="unanswered" and r["estado_nativo"] not in ("fora","insuficiente","refused") for r in part),
                          sql_equivalente=sum(r["equivalente"] for r in part),sql_semantico=sum(r["sql_semantico"] for r in part),
                          sql_executado=sum(bool(r["sql_executado"]) for r in part),
                          comparador_direto=sum(r["comparador_direto"] for r in part),
                          conjunta=sum(r["correta"] and r["sql_semantico"] and r["equivalente"] for r in part)))
        for category in dict.fromkeys(g["category"] for g in items):
            subset=[r for r in part if r["categoria"]==category]
            cats.append(dict(agente=s,categoria=category,n=len(subset),corretas=sum(r["correta"] for r in subset),
                             equivalentes=sum(r["equivalente"] for r in subset),sem_resposta=sum(r["sem_resposta"] for r in subset)))
    table.sort(key=lambda r:-r["corretas"])
    save_csv("metricas.csv",table)
    save_csv("categorias.csv",cats)
    pairs=[]
    for s,t in combinations(systems,2):
        for metric in ["correta","equivalente","sem_resposta"]:
            a={r["id"] for r in long if r["agente"]==s and r[metric]}
            b={r["id"] for r in long if r["agente"]==t and r[metric]}
            pairs.append(dict(agente_a=s,agente_b=t,metrica=metric,ambos=len(a&b),apenas_a=len(a-b),
                        apenas_b=len(b-a),nenhum=32-len(a|b),p_exato=exact_p(len(a-b),len(b-a)),
                        ids_apenas_a=" ".join(sorted(a-b)),ids_apenas_b=" ".join(sorted(b-a))))
    save_csv("pares.csv",pairs)
    (root/"resumo.json").write_text(json.dumps(table,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(table,ensure_ascii=False,indent=2))
    for r in pairs:
        if r["agente_a"]=="agent_datasus" and r["metrica"]=="correta": print(r)


if __name__=="__main__":
    main()
