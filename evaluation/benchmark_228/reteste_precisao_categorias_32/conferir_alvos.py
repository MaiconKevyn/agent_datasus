"""Confere a projeção pedida e os valores mostrados sem depender dos pareceres do juiz."""
import json
import re
from pathlib import Path

folder = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text())

items = {g["id"]:g for g in read(folder/"amostra.json")["items"]}
checks = {}
for k in ("NI08","NI09","NI14","NI19"):
    agent = "text-to-sql-chatbot" if k == "NI08" else "agent_datasus"
    a = read(folder/"attempts"/agent/(k+".json"))
    expected = items[k]["expected"]["rows"]
    gold = [[round(v,2) for v in row] for row in expected]
    produced = [[round(v,2) for v in row] for row in a["rows"]]
    text = a["answer"].replace("**","")
    if k == "NI08":
        # Record the text for reviewing year/value association in addition to SQL row ordering.
        shown = all(str(year) in text and f"{pct:.2f}".replace(".",",") in text for year,pct in gold)
    else:
        v = gold[0][0]
        literal = (f"{v:,}" if isinstance(v,int) else f"{v:,.2f}").translate(str.maketrans(".,",",."))
        shown = re.search(r"(?<![\d.,])"+re.escape(literal)+r"(?!\d)", text) is not None
    checks[k] = dict(agente=agent,projecao_igual=produced==gold,valores_publicados=shown,
                     esperado=gold,obtido=produced,resposta=a["answer"],sql=a["sql"],parametros=a.get("params"))
(folder/"conferencia_alvos.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+"\n")
for k,v in checks.items():
    print(k,v["projecao_igual"],v["valores_publicados"],v["obtido"])
