"""Reteste pareado com uma sessão independente por pergunta e o gabarito congelado."""
import os
import sys
import shutil
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ['BENCH_OUT'] = str(folder)
sys.path.insert(0, str(folder.parent))
from common import read
from run import run
from score import grade
import adjudicate
import grounding
import reconcile_answers

if __name__ == '__main__':
    baseline = folder.parent / 'comparativo_32'
    sample = folder / 'amostra.json'
    if sample.exists():
        assert sample.read_bytes() == (baseline / sample.name).read_bytes()
    else:
        shutil.copyfile(baseline / sample.name, sample)
    items = read(sample)['items']
    assert len(items) == len({r['id'] for r in items}) == 32
    app = folder.parents[2] / 'datasus'
    snapshot = folder / 'datasus-avaliado.tar.gz'
    files = sorted(f for f in app.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
    if not snapshot.exists():
        with tarfile.open(snapshot, 'w:gz') as tar:
            for f in files:
                tar.add(f, arcname=f.relative_to(app.parent))
    with tarfile.open(snapshot) as tar:
        assert set(tar.getnames()) == {str(f.relative_to(app.parent)) for f in files}
        assert all(tar.extractfile(str(f.relative_to(app.parent))).read()==f.read_bytes() for f in files)
    jobs = [('agent_datasus', item) for item in items]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, jobs))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(grade, jobs))
    adjudicate.main()
    grounding.main()
    reconcile_answers.main()
