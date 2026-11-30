"""Human-readable export of the frozen numeric and tabular gold answers."""
import csv,json
from decimal import Decimal
from pathlib import Path
folder=Path(__file__).resolve().parent
items=json.loads((folder/'ground_truth.json').read_text())
def fmt(v):
    if isinstance(v,str):return v
    val=format(Decimal(str(v)),',f')
    if '.' in val: val=val.rstrip('0').rstrip('.')
    return val.translate(str.maketrans(',.','.,'))
with (folder/'perguntas_e_gabarito.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['id','tema','pergunta','resposta_esperada','sql_esperado','sql_contraprova'])
    for t in items:
        a=' | '.join(', '.join(f'{c.replace("_"," ")}: {fmt(v)}' for c,v in zip(t['colunas'],row)) for row in t['linhas'])
        w.writerow([t['id'],t['tema'],t['pergunta'],a,t['sql_esperado'],t['sql_contraprova']])
