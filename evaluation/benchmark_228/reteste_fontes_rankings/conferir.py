"""Compara a tentativa integral, sua classificação e os dois recortes-alvo."""
import csv
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "reteste_brasilia"
INITIAL = ROOT.parent / "reteste_operacoes_validado"
TARGET = {"GT165","GT221"}

def read(p):
    return json.loads(p.read_text())

def write(p, value):
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")

def artifact(folder,kind,key):
    return read(folder/kind/"agent_datasus"/(key+".json"))

def target_checks(attempts, items):
    a = attempts["GT165"]
    value, = items["GT165"]["expected"]["rows"][0]
    results={"GT165":{"valor":value,"confere": a["rows"]==[[value]] and
                      f"{value:,.2f}".translate(str.maketrans(".,",",.")) in a["answer"]}}
    a=attempts["GT221"]
    cols=a["columns"] or []
    keys=["uf_hosp","cnes","hospital","mortalidade"]
    rows=[[row[cols.index(k)] for k in keys] for row in a["rows"] or []] if set(keys)<=set(cols) else []
    expected=[(uf,cnes,name,float(rate)) for uf,cnes,name,_,_,rate in items["GT221"]["expected"]["rows"]]
    actual=[(uf,cnes,name,round(rate,2)) for uf,cnes,name,rate in rows]
    def grouped(ranking):
        return {uf:[r[1:] for r in ranking if r[0]==uf] for uf in sorted({r[0] for r in ranking})}
    def appears(row):
        uf,cnes,name,rate=row
        return any(all(token in line for token in [uf,cnes,name,f"{rate:.2f}".replace(".",",")]) for line in a["answer"].splitlines())
    results["GT221"]={"ranking_por_uf":grouped(actual),"esperado":grouped(expected),
                      "confere":grouped(actual)==grouped(expected) and all(map(appears,expected))}
    return results

def main():
    sample=ROOT/"amostra.json"
    assert sample.read_bytes()==(BASE/"amostra.json").read_bytes()
    items={g["id"]:g for g in read(sample)["items"]}
    assert len(items)==100 and (ROOT/"database.sha256").read_bytes()==(BASE/"database.sha256").read_bytes()
    for folder in (ROOT,BASE):
        for kind in ("scores","attempts"):
            assert {p.stem for p in (folder/kind/"agent_datasus").glob("*.json")}==set(items)
    rows={}
    attempts={}
    for key,g in sorted(items.items()):
        a=attempts[key]=artifact(ROOT,"attempts",key)
        o=artifact(BASE,"attempts",key)
        old,new=[artifact(d,"scores",key) for d in (BASE,ROOT)]
        assert a["question"]==o["question"]==g["question"] and a["id"]==new["id"]==key
        assert all(c["model"]=="gpt-6-luna" and (c.get("http")!=200 or c.get("served_model")=="gpt-6-luna") for c in a["calls"] or [])
        rows[key]=dict(id=key,pergunta=g["question"],antes=old["label"],depois=new["label"],
                       mesma_resposta=(a["answer"]==o["answer"]),mesma_sql=(a["sql"],a["params"])==(o["sql"],o["params"]),
                       mesmos_dados=(a["columns"],a["rows"])==(o["columns"],o["rows"]),semantica=new["sql_semantic"],
                       equivalencia=new["result_accuracy"],motivo=new["reason"])
    checks=target_checks(attempts,items)
    write(ROOT/"conferencia_alvos.json",checks)
    # Mesmo comparador integral das rodadas anteriores, no diretório desta execução.
    spec=importlib.util.spec_from_file_location("auditoria_anterior",INITIAL/"conferir.py")
    audit=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.HERE=ROOT
    full=audit.verify(rows,items)
    evidence={r["id"] for r in full if r["equivalencia"] and r["tabela_textual_integral"] is True}
    old_accepted={k for k,r in rows.items() if r["antes"]=="Correct"}
    for key in ("GT077","GT115"):
        # Dois casos conferidos integralmente no reteste de Brasília.
        assert all(artifact(BASE,"attempts",key)[p]==artifact(INITIAL,"attempts",key)[p] for p in ("rows","columns","answer","sql","params"))
        old_accepted.add(key)
    assert old_accepted==set(items)-TARGET
    official={k for k,r in rows.items() if r["depois"]=="Correct"}
    # A previously accepted answer can also be verified by exact reproduction and the
    # independent full projection, including for tables smaller than the judge preview.
    reproductions = {r["id"] for r in full if r["equivalencia"] and r["id"] in old_accepted
                     and rows[r["id"]]["mesma_resposta"] and rows[r["id"]]["mesma_sql"]
                     and rows[r["id"]]["mesmos_dados"]
                     and attempts[r["id"]]["context"] == artifact(BASE,"attempts",r["id"])["context"]}
    evidence |= reproductions
    extra=evidence-official
    accepted=official|evidence
    with (ROOT/"comparacao_100.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(rows.values())))+["auditoria_integral_adicional"])
        w.writeheader()
        for key,r in rows.items(): w.writerow(dict(r,auditoria_integral_adicional=key in extra))
    summary=dict(protocolo=Counter(r["depois"] for r in rows.values()),preservados_protocolo=len(official&old_accepted),
                 corretas_apos_conferencia=len(accepted),preservados_apos_conferencia=len(old_accepted&accepted),
                 perdas_apos_conferencia=sorted(old_accepted-accepted),adicionais_verificados=sorted(extra),reproducoes_identicas_verificadas=sorted(extra & reproductions),
                 alvos={k:{"classe":rows[k]["depois"],"confere":v["confere"]} for k,v in checks.items()},
                 texto_sql_e_resultado=sum(k in official and r["semantica"] and r["equivalencia"] for k,r in rows.items()),
                 amostra_sha256=hashlib.sha256(sample.read_bytes()).hexdigest())
    write(ROOT/"resumo.json",summary)
    print(json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":
    main()
