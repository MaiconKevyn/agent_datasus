import hashlib
import os
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dotenv import dotenv_values
from preparar import DB, PROJECTS, dump, folder, read, snapshot
import json
frozen=read(folder/'congelamento.json')
assert snapshot()==frozen['arquivos']
assert hashlib.sha256((folder/'gabarito.json').read_bytes()).hexdigest()==frozen['gabarito_sha256']
dialogs=read(folder/'gabarito.json')
systems=['agent_datasus','text-to-sql-chatbot']
env=dict(os.environ, DATABASE_PATH=str(DB), OPENAI_API_KEY=dotenv_values(PROJECTS/'agent_datasus/.env')['OPENAI_API_KEY'],SQL_MODEL='gpt-6-luna', ANSWER_MODEL='gpt-6-luna',QUERY_TIMEOUT_S='120')
def run(pair):
    s,c=pair
    p=PROJECTS/s
    turns=[r['question'] for r in dialogs[c]['turnos']]
    dest=folder/'execucoes'/s/(c+'.json')
    dest.parent.mkdir(parents=True,exist_ok=True)
    proc=subprocess.run([str(p/'.venv/bin/python'),str(folder/'turnos.py')],cwd=p,env=env,input=json.dumps(turns),text=True,capture_output=True,timeout=650,check=True)
    responses=[json.loads(l[5:]) for l in proc.stdout.splitlines() if l.startswith('TURN ')]
    assert [r['question'] for r in responses]==turns
    dump(dest,responses)
    print(s,c,[r['state'] for r in responses],flush=True)
ids=list(dialogs)
random.Random(3011).shuffle(ids)
with ThreadPoolExecutor(4) as pool:
    jobs=[(s,c) for i,c in enumerate(ids) for s in (systems if i%2==0 else reversed(systems))]
    list(pool.map(run,jobs))
assert snapshot()==frozen['arquivos'] and DB.stat().st_mtime_ns==frozen['db_mtime_ns']
