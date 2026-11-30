"""Search for literal prompt reuse, besides the archived question-neighbor review."""
from pathlib import Path
import json,re,unicodedata

folder=Path(__file__).resolve().parent
root=folder.parents[1]
items=json.loads((folder/'ground_truth.json').read_text())
def normalize(v): return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',v.lower()).encode('ascii','ignore').decode()))
words=[normalize(t['pergunta']) for t in items]
assert len(set(words))==len(words)==50
seen=hits=0
for repo,dirs in [(root,('datasus','tests','docs','evaluation')), (root.parent/'text-to-sql-chatbot',('src','knowledge','eval','docs','frontend/src'))]:
    for d in dirs:
        for p in (repo/d).rglob('*'):
            if not p.is_file() or folder in p.parents or p.suffix not in ['.py','.txt','.yaml','.yml','.md','.ts','.tsx','.js']:continue
            v=normalize(p.read_text(errors='replace'))
            seen+=1; hits+=sum(q in v for q in words)
assert hits==0
(folder/'exposicao_literal.json').write_text(json.dumps(dict(arquivos_busca_literal=seen,coincidencias=hits,perguntas_distintas=len(set(words))),indent=2))
print(seen,hits)
