"""Avalia todo o complemento elegível da amostra com o protocolo original."""
import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

folder = Path(__file__).resolve().parent
os.environ['BENCH_OUT'] = str(folder)
sys.path.insert(0, str(folder.parent))
from common import read, dump
from run import run
from score import grade
import adjudicate
import grounding
import reconcile_answers

if __name__ == '__main__':
    source = folder.parent / 'reteste_brasilia'
    sample = read(source / 'amostra.json')['items']
    ids = {r['id'] for r in sample}
    items = [{k: r[k] for k in sample[0]} for r in read(source / 'ground_truth_revisado.json')
             if r['status'] in ('Valid','Corrected') and not r.get('sampling_exclusion') and r['id'] not in ids]
    assert len(items) == len({r['id'] for r in items}) == 32
    dump(folder / 'amostra.json', {'items': items})
    jobs = [('agent_datasus', item) for item in items]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, jobs))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(grade, jobs))
    adjudicate.main()
    grounding.main()
    reconcile_answers.main()
