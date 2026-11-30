"""Auditoria complementar. Não altera a classificação do juiz nem é importada pelo agente."""
import csv
from io import StringIO
import json
import re
from collections import Counter
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "reteste_cid_cobertura"
DB = HERE.parents[3] / "databases/sihrd9.duckdb"


def read(path):
    return json.loads(path.read_text())


def save_csv(name, rows):
    with (HERE/name).open("w",newline="",encoding="utf-8-sig") as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# Projeções das entidades e das medidas pedidas, sem as colunas auxiliares das duas SQLs.
PROJECT = {
    "GT051": ("uf_res municipio_res aihs", [0,1,2]),
    "GT063": ("idade media_dias", [0,1]),
    "GT068": ("procedimento aihs_distintas", [0,1]),
    "GT077": ("codigo_res municipio_res uf_res media_dias", [0,1,2,3]),
    "GT081": ("sexo procedimento aihs_distintas", [0,1,2]),
    "GT113": ("municipio_res mortalidade", [0,2]),
    "GT115": ("especialidade cnes valor_total", [1,2,3]),
    "GT116": ("cid_principal inicial final diferenca", [0,1,2,3]),
    "GT121": ("municipio_res uf_res", [0,1]),
    "GT126": ("quantil grupos minimo maximo", [0,1,2,3]),
    "GT127": ("cid_principal inicial final diferenca", [0,1,2,3]),
    "GT129": ("cid_principal", [0]),
    "GT192": ("vinculo_previdenciario aihs", [0,1]),
    "GT205": ("municipio_res taxa_uti", [0,3]),
    "GT209": ("especialidade cnes mortalidade", [0,1,5]),
    "GT211": ("ano_entrada capitulo_cid percentual_aihs", [0,1,3]),
    "GT216": ("ano_saida media_movel", [0,1]),
    "GT227": ("sexo faixa_idade procedimento aihs_distintas", [0,1,2,3]),
}


def verify(rows, items):
    with duckdb.connect(str(DB),read_only=True) as c:
        lookup=dict(c.execute("select CID, DESCRICAO from cid_manuais union all select CID, DESCRICAO from cid").fetchall())
    checks=[]
    for code,(projection, refs) in PROJECT.items():
        a=read(HERE/"attempts/agent_datasus"/(code+".json"))
        keys=projection.split()
        pred=[]
        cols=a.get("columns") or []
        for row in a.get("rows") or []:
            cells=dict(zip(cols,row))
            if not set(keys)<=cells.keys():
                break
            values=[cells[k] for k in keys]
            if code in {"GT116","GT127"}:
                values[0]=lookup.get(values[0],values[0])
            if code=="GT227":
                values[1]={"0–17":"<18","18–64":"18-64"}.get(values[1],values[1])
            pred.append(values)
        expected=[[r[k] for k in refs] for r in items[code]["expected"]["rows"]]
        def normalized(row):
            return tuple(round(v,2) if isinstance(v,float) else re.sub(r"\s*/\s*", "/", v) if isinstance(v,str) else v for v in row)
        gold=Counter(normalized(r) for r in expected)
        actual=Counter(normalized(r) for r in pred)
        textual = None
        if len(a.get("rows") or []) > 50:
            table = list(csv.reader(StringIO(a["answer"]),delimiter="\t"))
            if table and table[-1][0].startswith("Total de grupos apresentados:"):
                table.pop()
            def shown(k, v):
                if v is None:
                    return "Sem informação"
                if isinstance(v, (float,int)) and k not in {"codigo_res","codigo_municipio","ano","ano_entrada","ano_saida"}:
                    numeric = f"{v:,.2f}" if isinstance(v,float) else f"{v:,}"
                    return numeric.translate(str.maketrans(".,", ",."))
                return str(v)
            def matches(k, value, literal):
                if k == "cid_principal" and literal.startswith(str(value)+" ("):
                    return True
                return shown(k,value)==literal
            textual = (len(table)-1==len(a["rows"]) and all(
                len(line)>=len(cols) and all(matches(k,v,text) for k,v,text in zip(cols,r,line))
                for r,line in zip(a["rows"],table[1:])))
        checks.append(dict(id=code,classe=rows[code]["depois"],campos=projection,linhas_ref=len(expected),
                           linhas_saída=len(a.get("rows") or []),coincidentes=sum((actual&gold).values()),
                           equivalencia=(gold==actual),tabela_textual_integral=textual,exemplo_ausente=next(iter(gold-actual),None),
                           exemplo_excedente=next(iter(actual-gold),None)))
    save_csv("conferencia_18.csv",checks)
    return checks


def main():
    assert (HERE/"amostra.json").read_bytes()==(BASE/"amostra.json").read_bytes()
    assert (HERE/"database.sha256").read_bytes()==(BASE/"database.sha256").read_bytes()
    items={g["id"]:g for g in read(HERE/"amostra.json")["items"]}
    assert len(items)==100 and len(list((HERE/"attempts/agent_datasus").glob("*.json")))==100
    rows={}
    for code,g in sorted(items.items()):
        scores=[read(d/"scores/agent_datasus"/(code+".json")) for d in (BASE,HERE)]
        a=read(HERE/"attempts/agent_datasus"/(code+".json"))
        assert a["question"]==g["question"] and a["id"]==code
        assert a["calls"] and all(c["model"]==c.get("served_model")=="gpt-6-luna" for c in a["calls"] if c.get("http")==200)
        prev,new=scores
        rows[code]=dict(id=code,pergunta=g["question"],antes=prev["label"],depois=new["label"],
                        sql_semantica=new["sql_semantic"],equivalencia_juiz=new["result_accuracy"],motivo=new["reason"])
    save_csv("comparacao_100.csv",list(rows.values()))
    checks=verify(rows,items)
    labels=Counter(r["depois"] for r in rows.values())
    losses=[k for k,r in rows.items() if r["antes"]=="Correct" and r["depois"]!="Correct"]
    gains=[k for k,r in rows.items() if r["antes"]!="Correct" and r["depois"]=="Correct"]
    assert sum(r["antes"]=="Correct" for r in rows.values())==83
    summary=dict(distribuicao=labels,acertos_mantidos=83-len(losses),ganhos=gains,regressoes=losses,
                 texto_e_sql=sum(r["depois"]=="Correct" and r["sql_semantica"] and r["equivalencia_juiz"] for r in rows.values()),
                 verificacao_complementar=[r["id"] for r in checks if r["equivalencia"]])
    (HERE/"resumo.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":
    main()
