"""One cold session. stdin contains only an opaque session id and the question."""
import json
import os
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

import httpx

MODEL = 'gpt-6-luna'
DB = Path(os.environ['BENCH_DB']).resolve()
PROJECT = Path.cwd()
SYSTEM = PROJECT.name
sys.path.insert(0, str(PROJECT))
calls = []

def observe_transport(httpx):
    send = httpx.Client.send
    def observed(self, request, **options):
        if request.method != 'POST' or request.url.path.rstrip('/').split('/')[-1] not in ('responses','completions'):
            return send(self,request,**options)
        obj=json.loads(request.content)
        if obj['model']!=MODEL: raise RuntimeError('Unexpected model '+obj['model'])
        if obj.get('stream'): raise RuntimeError('Expected synchronous runtime')
        obj.pop('seed',None)
        obj.pop('temperature',None)
        if request.url.path.endswith('/responses'):
            obj['reasoning']={**obj.get('reasoning',{}),'effort':'low'}
        else: obj['reasoning_effort']='low'
        headers=request.headers.copy()
        del headers['content-length']
        req=httpx.Request(request.method,request.url,headers=headers,json=obj,extensions=request.extensions)
        entry={'model':obj['model']}
        calls.append(entry)
        response=send(self,req,**options)
        entry['http']=response.status_code
        if response.is_success:
            response.read()
            data=response.json()
            entry['served_model']=data.get('model')
            if data.get('model')!=MODEL: raise RuntimeError('Served model mismatch')
            entry['usage']=data.get('usage')
        return response
    httpx.Client.send=observed

def init():
    if SYSTEM=='agent_datasus':
        from datasus.config import Settings
        from datasus.database import Database
        from datasus.planner import Planner
        from datasus.service import Agent
        cfg=replace(Settings.load(),model=MODEL,api_key=os.environ['OPENAI_API_KEY'],model_timeout=90,sql_timeout=120)
        assert cfg.database.samefile(DB)
        db=Database(cfg)
        agent=Agent(Planner(cfg,db.outcomes_complete),db)
        def ask(q,sid):
            r=agent.ask(q)
            v=r['consulta'] or {}
            status=r['estado']
            return dict(state=status,answer=r['resposta'],context=r['contexto'],sql=v.get('sql'),params=v.get('parametros'),
                rows=v.get('linhas'),columns=v.get('colunas'),sql_seconds=r['metricas']['sql_ms']/1000 if v else None,
                executed=bool(v),kind='answered' if status in ('respondido','sem_registros') else 'error' if status=='erro' else 'unanswered')
    elif SYSTEM=='agent-txt2sql-langgraph':
        from langchain_community.utilities import SQLDatabase
        from src.agent.simple_orchestrator import SimpleAgentOrchestrator
        from src.application.config.simple_config import ApplicationConfig
        from duckdb_engine import CursorWrapper
        from threading import Timer
        sql_execute=CursorWrapper.execute
        def timed(cursor,*args,**kw):
            timer=Timer(120,cursor._CursorWrapper__c.interrupt)
            timer.start()
            try: return sql_execute(cursor,*args,**kw)
            finally:
                timer.cancel()
                timer.join()
        CursorWrapper.execute=timed
        factory=SQLDatabase.from_uri.__func__
        def readonly(cls, uri, **opts):
            return factory(cls,uri,engine_args={'connect_args':{'read_only':True}},**opts)
        SQLDatabase.from_uri=classmethod(readonly)
        agent=SimpleAgentOrchestrator(ApplicationConfig(database_path='duckdb:///'+str(DB),llm_model=MODEL,llm_timeout=90,llm_max_retries=0))
        def ask(q,sid):
            r=agent.process_query(q,session_id=sid)
            comp=r.get('metadata',{}).get('latency_by_component',{})
            status='unanswered' if r.get('needs_clarification') else 'answered' if r.get('success') else 'error'
            return dict(state=r.get('answerability'),answer=r.get('response',''),sql=r.get('sql_query'),rows=r.get('results'),
                error=r.get('error_message'),sql_seconds=sum(v for k,v in comp.items() if k.startswith('sql_execution')) if 'sql_execution' in comp else None,
                executed=bool(r.get('sql_query') and r.get('technical_success')),kind=status)
    elif SYSTEM=='health-system-chatbot':
        sys.path.insert(0,str(PROJECT/'src'))
        from health_system_chatbot.chat import run_chat
        from health_system_chatbot.config import load_config
        from health_system_chatbot.artifacts import load_stage1_context
        cfg=load_config(PROJECT)
        assert cfg.db_path.samefile(DB) and cfg.active_chat_engine=='sus'
        ctx=load_stage1_context(PROJECT,db_path=DB)
        def ask(q,sid):
            r=run_chat(q,config=cfg,stage1_context=ctx,show_sql=True,show_debug=True,allow_llm=True,write_trace=False,write_audit_log=False)
            d=r.developer_context or {}
            return dict(state=r.status,answer=r.answer_pt,sql=r.sql,rows=d.get('rows'),columns=d.get('columns'),attempts=d.get('attempts'),
                sql_seconds=(r.evidence or {}).get('elapsed_seconds'),executed=bool(r.sql and r.status=='answered'),
                kind='answered' if r.status=='answered' else 'unanswered' if r.status in ('refused','needs_clarification','clarification') else 'error')
    else:
        from src.agent import TextToSQLAgent
        from src.db import Database
        db=Database(str(DB),threads=4)
        agent=TextToSQLAgent(db=db)
        def ask(q,sid):
            r=agent.ask(q)
            v=r.result
            return dict(state='answered' if v else 'refused' if not r.answerable else 'failed',answer=r.answer,
                sql=v.sql if v else r.sql,rows=v.rows if v else None,columns=v.columns if v else None,
                sql_seconds=v.elapsed_s if v else None,attempts=r.attempts,errors=r.errors,executed=v is not None,
                kind='answered' if v else 'unanswered' if not r.answerable else 'error')
    return ask

def main():
    item=json.load(sys.stdin)
    import duckdb
    scratch=tempfile.TemporaryDirectory(prefix="sihrd-bench-")
    native_connect=duckdb.connect
    def connect(*args,**opts):
        database=args[0] if args else opts.get('database')
        if database and str(database)==str(DB):
            opts['config']={'memory_limit':'6GB','max_temp_directory_size':'6GB',**opts.get('config',{}),'threads':'4','enable_external_access':'false','temp_directory':scratch.name}
            if SYSTEM=='agent-txt2sql-langgraph':
                opts['config'].pop('enable_external_access')
                conn=native_connect(*args,**opts)
                conn.execute('SET enable_external_access=false')
                return conn
        return native_connect(*args,**opts)
    duckdb.connect=connect
    from openai import OpenAI
    original_init=OpenAI.__init__
    def configured(self,*args,**kw):
        kw.update(max_retries=0,timeout=90)
        original_init(self,*args,**kw)
    OpenAI.__init__=configured
    observe_transport(httpx)
    try:
        import httpx2
    except ImportError:
        pass
    else:
        if httpx2.Client is not httpx.Client: observe_transport(httpx2)
    ask=init()
    start=time.perf_counter()
    try: result=ask(item['question'],item['session'])
    except Exception as e: result=dict(kind='error',error=type(e).__name__+': '+str(e)[:500],answer='',executed=False)
    result.update(latency=time.perf_counter()-start,calls=calls)
    print('BENCH_RESULT '+json.dumps(result,default=str,ensure_ascii=False))

if __name__=='__main__': main()

