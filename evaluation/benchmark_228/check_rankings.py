"""Guard join cardinality and rank mortality by unrounded rates before display."""
from common import *
from finalize import freeze
from validation_report import main as report

def main():
    items=read(OUT/'ground_truth_revisado.json')
    by={x['id']:x for x in items}
    if by['GT221'].get('ranking_check'):return
    with connection() as con:
        q='SELECT (SELECT count(*)-count(distinct CID) FROM cid), (SELECT count(*)-count(distinct CID) FROM cid_manuais), (SELECT count(*) FROM cid JOIN cid_manuais USING(CID))'
        d=execute(con,q)
        assert d['rows'][0][0]==d['rows'][0][1]==0
        by['GT174']['join_check']={'sql':q,'result':d,'notes':'Cada lookup admite no máximo uma linha por CID. Sobreposição entre dois lookups únicos ainda produz uma única linha no duplo LEFT JOIN.'}
        assert all(row[0] is not None for row in by['GT174']['expected']['rows'])
        x=by['GT221']
        sql=x['sql'].replace('ORDER BY taxa_mortalidade DESC','ORDER BY (mortes_uti * 1.0 / total_uti) DESC')
        assert sql!=x['sql']
        res=execute(con,sql)
        assert res['ok'] and len(res['rows'])==10
        assert {r[0] for r in res['rows']}=={'MA','RS'}
        x['ranking_check']=dict(previous_sql=x['sql'],previous_rows=x['expected']['rows'],note='Taxa sem arredondamento na janela; duas casas somente na coluna exibida. Conferidos cinco hospitais de cada UF.')
        x.update(sql=sql,expected=res,manual_reason=x['ranking_check']['note'],status='Corrected')
    sample=read(OUT/'amostra.json')
    freeze(items)
    assert [(x['id'],x['question']) for x in sample['items']]==[(x['id'],x['question']) for x in read(OUT/'amostra.json')['items']]
    report()

if __name__=='__main__':main()

