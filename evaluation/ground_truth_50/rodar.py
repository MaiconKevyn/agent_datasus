"""Run the public pilot and the unchanged source chatbot as separate HTTP apps."""
import concurrent.futures
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
import httpx
from dotenv import dotenv_values
from validar import folder
from common import DB,PROJECTS,dump,read

agents=['agent_datasus','text-to-sql-chatbot']
ports=[18815,18816]
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def sources(repo,subdirs):
    return {str(f.relative_to(repo)):sha(f) for sub in subdirs for f in sorted((repo/sub).rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix in ('.py','.yaml','.json','.md','.js','.html','.css')}

def run(agent, qid, question, client):
    url=f'http://127.0.0.1:{ports[agents.index(agent)]}'
    start=time.perf_counter()
    if agent==agents[0]:
        res=client.post(url+'/api/chat',json=dict(pergunta=question));res.raise_for_status(); d=res.json()
        query=d['consulta'] or {}
        out=dict(state=d['estado'],answer=d['resposta'],context=d['contexto'],sql=query.get('sql'),rows=query.get('linhas'),columns=query.get('colunas'),truncated=query.get('truncado'))
    else:
        state='answered'; answer=''; query={}; sql=None; context=[]; err=None
        with client.stream('GET',url+'/api/ask',params={'q':question}) as res:
            res.raise_for_status()
            for line in res.iter_lines():
                if not line.startswith('data:'): continue
                ev=json.loads(line[5:]); tag=ev['type']
                if tag=='token': answer+=ev['text']
                elif tag=='sql': sql=ev['sql']
                elif tag=='result': query=ev['result']
                elif tag=='clarify_geography': state='esclarecer'
                elif tag=='refused': state='fora'
                elif tag=='assumptions':context=ev['assumptions']
                elif tag=='failure': state='erro';err=ev.get('message')
        out=dict(state=state,answer=answer,context=context,sql=sql,rows=query.get('rows'),columns=query.get('columns'),truncated=query.get('truncated'),error=err)
    out.update(id=qid,pergunta=question,segundos=time.perf_counter()-start)
    directory=folder/'execucoes'/agent;directory.mkdir(exist_ok=True,parents=True)
    dump(directory/(qid+'.json'),out)
    print(agent,qid,out['state'],round(out['segundos'],2),flush=True)

if __name__=='__main__':
    checkout=Path(sys.argv[1]).resolve()
    pilot=checkout/'repo'; original=PROJECTS/agents[1]; oracle=folder/'ground_truth.json'
    assert not git(pilot,'status','--porcelain') and git(pilot,'rev-parse','HEAD')==git(pilot,'ls-remote','origin','refs/heads/main').split()[0]
    assert len(read(oracle))==50 and len(read(folder/'exposicao.json')['vizinhas'])==50
    assert not (folder/'execucoes').exists() and not (pilot/'.env').exists()
    ref=read(folder.parent/'benchmark_228/conversas_novas_geografia/congelamento.json')
    assert DB.stat().st_size==ref['db_bytes'] and DB.stat().st_mtime_ns==ref['db_mtime_ns']
    before=sources(original,['src','knowledge']); base=sources(pilot,['datasus'])
    freeze=dict(sha256_ground_truth=sha(oracle),sha256_itens=sha(folder/'itens.txt'),sha256_exposicao=sha(folder/'exposicao.json'),pilot_commit=git(pilot,'rev-parse','HEAD'),original_commit=git(original,'rev-parse','HEAD'),original_trabalhando_com_modificacoes=bool(git(original,'status','--porcelain')),fontes_original=before,fontes_piloto=base,db_bytes=DB.stat().st_size,db_mtime_ns=DB.stat().st_mtime_ns,modelo='gpt-6-luna',esforco='low')
    dump(folder/'congelamento.json',freeze)
    creds=dotenv_values(PROJECTS/'agent_datasus/.env',interpolate=False)
    en=dict(os.environ,DATABASE_PATH=str(DB),OPENAI_API_KEY=creds['OPENAI_API_KEY'],SQL_MODEL='gpt-6-luna',ANSWER_MODEL='gpt-6-luna',QUERY_TIMEOUT_S='15')
    procs=[]
    try:
        with os.fdopen(os.open(pilot/'.env',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as fi:
            for k in ('DATABASE_PATH','OPENAI_API_KEY','SQL_MODEL','ANSWER_MODEL'):print(k+'='+en[k],file=fi)
        setups=["from datasus.api import app","""from openai.resources.chat.completions import Completions
original=Completions.create
def configured(self,**kw):
    assert kw['model']=='gpt-6-luna'
    kw['reasoning_effort']='low'
    return original(self,**kw)
Completions.create=configured
from src import api
from src.db import Database
from src.agent import TextToSQLAgent
api._db=Database(os.environ['DATABASE_PATH'],threads=4)
api._agent=TextToSQLAgent(api._db)
app=api.app"""]
        for repo,python,setup,port in zip([pilot,original],[checkout/'venv/bin/python',original/'.venv/bin/python'],setups,ports):
            code='import os,sys,uvicorn\nsys.path.insert(0,os.getcwd())\n'+setup+f'\nuvicorn.run(app,host="127.0.0.1",port={port},log_level="error",access_log=False)'
            procs.append(subprocess.Popen([str(python),'-I','-c',code],env=en,cwd=repo))
        with httpx.Client(timeout=180,trust_env=False) as cli:
            for i,port in enumerate(ports):
                for attempt in range(100):
                    assert procs[i].poll() is None
                    try:
                        r=cli.get(f'http://127.0.0.1:{port}'+('/api/status' if i==0 else '/api/health'));r.raise_for_status();break
                    except httpx.ConnectError: time.sleep(.25)
                else:raise RuntimeError('startup')
            questions=[(x['id'],x['pergunta']) for x in read(oracle)]
            random.Random(3050).shuffle(questions)
            def series(agent,order):
                for qid,q in order: run(agent,qid,q,cli)
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                jobs=[pool.submit(series,agents[0],questions),pool.submit(series,agents[1],questions[25:]+questions[:25])]
                for job in jobs:job.result()
        assert sha(oracle)==freeze['sha256_ground_truth'] and sources(original,['src','knowledge'])==before and sources(pilot,['datasus'])==base
        assert DB.stat().st_mtime_ns==freeze['db_mtime_ns']
        print('100 turnos; integridade conferida',flush=True)
    finally:
        for proc in procs:proc.terminate()
        for proc in procs:proc.wait(90)
        (pilot/'.env').unlink(missing_ok=True)
