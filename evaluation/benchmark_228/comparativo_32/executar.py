"""Reavalia os três agentes sobre o complemento de 32 perguntas já congelado."""
import hashlib
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ['BENCH_OUT'] = str(folder)
sys.path.insert(0, str(folder.parent))
from common import read
from run import SYSTEMS, provenance, run
from score import grade
from report import generate
import adjudicate
import grounding
import reconcile_answers


def main():
    baseline = folder.parent / 'auditoria_exposicao'
    shutil.copyfile(baseline / 'amostra.json', folder / 'amostra.json')
    items = read(folder / 'amostra.json')['items']
    ids = {g['id'] for g in items}
    assert len(ids) == len(items) == 32
    assert not ids.intersection(g['id'] for g in read(folder.parent/'comparativo_atualizado/amostra.json')['items'])
    for stage in ('scores', 'attempts'):
        src = baseline / stage / 'agent_datasus'
        assert {f.stem for f in src.glob('*.json')} == ids
        shutil.copytree(src, folder / stage / 'agent_datasus', dirs_exist_ok=True)
    provenance()
    others = [s for s in SYSTEMS if s != 'agent_datasus']
    jobs = [(name, item) for n, item in enumerate(items)
            for name in (others[n % len(others):] + others[:n % len(others)])]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, jobs))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(grade, jobs))
    adjudicate.main()
    grounding.main()
    reconcile_answers.main()
    for agent in SYSTEMS:
        for stage in ('attempts','scores'):
            assert {f.stem for f in (folder/stage/agent).glob('*.json')} == ids
        for item in items:
            a = read(folder/'attempts'/agent/(item['id']+'.json'))
            assert a['question'] == item['question']
            assert all(c['model']=='gpt-6-luna' and
                       (c.get('http')!=200 or c.get('served_model')=='gpt-6-luna') for c in a['calls'] or [])
    generate()
    for stage in ('scores','attempts'):
        for src in (baseline/stage/'agent_datasus').glob('*.json'):
            assert src.read_bytes() == (folder/stage/'agent_datasus'/src.name).read_bytes()


if __name__ == '__main__':
    main()
