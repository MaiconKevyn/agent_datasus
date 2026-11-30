"""Reconcile archived expectations; calculate currency sums in integer cents before scoring."""
import importlib.util
import re
from common import *

MONEY=re.compile(r'\bsum\(\s*((?:\w+\.)?"?VAL_(?:TOT|SP|UTI|SH)"?)\s*\)',re.I)
def fixed_sql(sql):
    return MONEY.sub(r'SUM(CAST(\1 AS DECIMAL(18,2)))',sql)

def main():
    from finalize import freeze
    from validation_report import main as report
    from score import ab
    items=read(OUT/'ground_truth_revisado.json')
    sample=read(OUT/'amostra.json')
    if (OUT/'contraprova_monetaria.json').exists() and all(not MONEY.search(x['sql']) for x in items if x['status'] in ('Valid','Corrected')):return
    historical={x['source'][2:]:x for x in map(json.loads,(AB/'gt_sihrd9.jsonl').read_text().splitlines())}
    checks={}
    with connection() as con:
        fields=['VAL_TOT','VAL_SP']
        profile_sql='SELECT '+', '.join(f'count(*) FILTER (WHERE abs({v}-round({v},2))>0.000001) AS subcent_{v}, fsum({v}) AS fsum_{v}, sum(cast({v} as decimal(18,2))) AS exato_{v}' for v in fields)+' FROM internacao'
        profile=execute(con,profile_sql)
        assert profile['ok']
        row=profile['rows'][0]
        assert row[0]==row[3]==0
        assert abs(float(row[1])-float(row[2]))<.01 and abs(float(row[4])-float(row[5]))<.01
        for x in items:
            prev=historical.get(x['id']) or {}
            old=prev.get('gold_result') or {}
            if old.get('ok') and not old.get('truncated') and (prev.get('gold_sql') or '').strip().rstrip(';')==x['sql'].strip().rstrip(';') and x['expected']['ok']:
                checks[x['id']]=ab.compare(x['expected'],old,None)
            if x['status'] not in ('Valid','Corrected') or not MONEY.search(x['sql']):continue
            sql=fixed_sql(x['sql'])
            if x['id']=='GT053':sql=re.sub(r',\s*0\)(\s+AS)',r', 2)\1',sql,flags=re.I)
            result=execute(con,sql)
            if not result['ok']:
                raise RuntimeError((x['id'],result))
            # JSON numbers, preserving cents within the SIH-RD value range.
            from decimal import Decimal
            result['rows']=[[float(v) if isinstance(v,Decimal) else v for v in rr] for rr in result['rows']]
            x['monetary_validation']=dict(previous_sql=x['sql'],previous_preview=x['expected']['rows'][:4],unit='BRL',decimal_places=2)
            x.update(sql=sql,expected=result,status='Corrected')
            x['manual_reason']=(x.get('manual_reason','')+' Soma monetária reexecutada em centavos (DECIMAL).').strip()
    ids=[(x['id'],x['question']) for x in sample['items']]
    freeze(items)
    assert ids==[(x['id'],x['question']) for x in read(OUT/'amostra.json')['items']]
    report()
    dump(OUT/'contraprova_monetaria.json',dict(profile_sql=profile_sql,profile=profile,
         historical_strict_checks=checks,corrected=[x['id'] for x in items if x.get('monetary_validation')]))

if __name__=='__main__':main()

