import argparse
import hashlib
import tarfile
import re
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor
from common import *

SYSTEMS=['agent_datasus','agent-txt2sql-langgraph','health-system-chatbot','text-to-sql-chatbot']
def provenance():
    out={}
    for name in SYSTEMS:
        p=PROJECTS/name
        def cmd(*args):return subprocess.check_output(args,cwd=p,text=True)
        sources=[f for d in ['datasus','src','knowledge'] if (p/d).is_dir() for f in sorted((p/d).rglob('*'))
            if f.is_file() and f.suffix in ('.py','.yaml','.json','.md','.csv') and '__pycache__' not in f.parts]
        out[name]=dict(commit=cmd('git','rev-parse','HEAD').strip(),branch=cmd('git','branch','--show-current').strip(),
            source_sha256={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources},
            environment=cmd(str(p/'.venv/bin/python'),'-m','pip','freeze').splitlines())
        with tarfile.open(OUT/(name+'-runtime.tar.gz'),'w:gz') as tar:
            runtime_docs = list((p/'docs').rglob('*')) if name=='health-system-chatbot' else []
            for f in sources+runtime_docs:
                if f.is_file() and f.suffix in ('.py','.json','.csv','.md','.yaml','.jsonl') and 'ground_truth' not in f.name:
                    tar.add(f,arcname=str(f.relative_to(p)),recursive=False)
    dump(OUT/'versions.json',out)

def run(pair,smoke=False):
    system,item=pair
    folder=OUT/('smoke' if smoke else 'attempts')/system
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(item['id']+'.json')
    if dest.exists() and not smoke:
        if read(dest)['question']!=item['question']: raise ValueError('Amostra mudou')
        return
    p=PROJECTS/system
    env={**os.environ,'OPENAI_API_KEY':dotenv_values(ROOT/'.env')['OPENAI_API_KEY'],'BENCH_DB':str(DB),'DATABASE_PATH':str(DB),
        'CHATBOT_DB_PATH':str(DB),'CHATBOT_CHAT_ENGINE':'sus','CHATBOT_LLM_MODEL':MODEL,'CHATBOT_LLM_REASONING_EFFORT':'low',
        'CHATBOT_SQL_TIMEOUT_SECONDS':'120','QUERY_TIMEOUT_S':'120','SQL_MODEL':MODEL,'ANSWER_MODEL':MODEL,
        'LANGSMITH_TRACING':'false','LANGCHAIN_TRACING_V2':'false','PYDANTIC_AI_NO_BANNER':'1'}
    start=time.monotonic()
    try:
        proc=subprocess.run([str(p/'.venv/bin/python'),str(HERE/'worker.py')],cwd=p,env=env,
            input=json.dumps(dict(session=str(uuid.uuid4()),question=item['question'])),text=True,capture_output=True,timeout=180)
        if proc.returncode:
            msg=re.sub(r'sk-[\w-]+','[redacted]',proc.stderr)
            raise RuntimeError(system+' adapter failed: '+msg[-1500:])
        result=json.loads(next(l.removeprefix('BENCH_RESULT ') for l in reversed(proc.stdout.splitlines()) if l.startswith('BENCH_RESULT ')))
    except subprocess.TimeoutExpired:
        result=dict(kind='error',answer='',error='wall_timeout_180s',executed=False,calls=None,latency=None)
    result.update(wall_seconds=time.monotonic()-start,system=system,id=item['id'],question=item['question'])
    dump(dest,result)
    print(system,item['id'],result['kind'],round(result['wall_seconds'],1),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--smoke',action='store_true');args=ap.parse_args()
    if args.smoke: items=[{'id':'smoke','question':'Quantas internações tiveram alta em 14 de fevereiro de 2017?'}]
    else:
        provenance()
        items=read(OUT/'amostra.json')['items']
    # Four lanes, one question per fresh process. Wait for all four before advancing.
    with ThreadPoolExecutor(4) as pool:
        for i,item in enumerate(items):
            agents=SYSTEMS[i%4:]+SYSTEMS[:i%4]
            list(pool.map(lambda pair:run(pair,args.smoke),[(s,item) for s in agents]))

if __name__=='__main__':main()

