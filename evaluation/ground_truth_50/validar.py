import hashlib
import json
import sys
from pathlib import Path

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'benchmark_228'))
from common import DB, connection, dump, execute

def items():
    sample=[]
    for block in (folder/'itens.txt').read_text().strip().split('\n\n'):
        lines=block.splitlines()
        if lines[0].startswith('# '): theme=lines.pop(0)[2:]
        q,sql,check=lines
        sample.append(dict(id=f"V{len(sample)+1:02}",tema=theme,pergunta=q,sql_esperado=sql,sql_contraprova=check))
    return sample

if __name__=='__main__':
    sample=items()
    assert len(sample)==50 and len({s['tema'] for s in sample})==10
    errors=[]
    with connection() as c:
        for item in sample:
            a,b=[execute(c,item[k]) for k in ('sql_esperado','sql_contraprova')]
            if not (a['ok'] and b['ok'] and a['rows'] and a['rows']==b['rows'] and not a['truncated'] and all(None not in r for r in a['rows'])):
                errors.append((item['id'],a,b));continue
            item.update(colunas=a['columns'],linhas=a['rows'],resposta_esperada='; '.join(', '.join(f'{col} = {v}' for col,v in zip(a['columns'],r)) for r in a['rows']))
            print(item['id'],item['resposta_esperada'],flush=True)
    if errors: raise ValueError(errors)
    dump(folder/'ground_truth.json',sample)
