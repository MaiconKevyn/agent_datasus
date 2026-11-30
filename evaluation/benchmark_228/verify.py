"""Verify coverage and recompute the key denominators from per-attempt records."""
import csv
import hashlib
from collections import Counter
from common import *
from run import SYSTEMS

def main():
    original=read(SOURCE)
    revised=read(OUT/'ground_truth_revisado.json')
    sample=read(OUT/'amostra.json')
    assert sample['source_sha256']==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert len(original)==len(revised)==len({x['id'] for x in revised})==228
    assert {x['id'] for x in original}=={x['id'] for x in revised}
    by_id={x['id']:x for x in revised}
    ids={x['id'] for x in sample['items']}
    assert len(ids)==len(sample['items'])==100
    for g in sample['items']:
        r=by_id[g['id']]
        assert r['status'] in ('Valid','Corrected') and r['confirmation']['ok'] and r['expected']['ok'] and not r['expected']['truncated']
        assert not r['sampling_exclusion'] and all(g[k]==r[k] for k in g)
    summary={r['agent']:r for r in csv.DictReader((OUT/'metricas.csv').open())}
    verification={}
    for system in SYSTEMS:
        pred=[read(p) for p in (OUT/'attempts'/system).glob('*.json')]
        graded=[read(p) for p in (OUT/'scores'/system).glob('*.json')]
        assert len(pred)==len(graded)==100
        assert {x['id'] for x in pred}=={x['id'] for x in graded}==ids
        for a in pred:
            assert a['system']==system and a['question']==by_id[a['id']]['question']
            if a['calls'] is None:assert a.get('error')=='wall_timeout_180s'
            else:
                assert a['calls'],(system,a['id'],'missing HTTP telemetry')
                assert all(c['model']==MODEL and (c.get('http')!=200 or c['served_model']==MODEL) for c in a['calls'])
        counts=Counter(r['label'] for r in graded)
        assert set(counts)<=set(['Correct','Incorrect','Partially Correct','Execution Error','Unanswered'])
        assert float(summary[system]['answer_accuracy'])==counts['Correct']/100
        verification[system]=dict(n=len(pred),labels=counts,http_calls=sum(len(a['calls'] or []) for a in pred))
    dump(OUT/'verificacao.json',verification)
    print(verification)

if __name__=='__main__':main()

