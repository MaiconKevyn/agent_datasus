"""Each isolated worker receives just the user turns of one conversation."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter

project=Path.cwd()
sys.path.insert(0,str(project))
model=os.environ['SQL_MODEL']
questions=json.load(sys.stdin)
if project.name=='agent_datasus':
    from openai.resources.responses import Responses
    original=Responses.create
    def create(self,**kw):
        assert kw['model']==model
        return original(self,**kw,reasoning={'effort':'low'})
    Responses.create=create
    from datasus.config import Settings
    from datasus.database import Database
    from datasus.planner import Planner
    from datasus.service import Agent
    cfg=replace(Settings.load(),model=model,sql_timeout=120,model_timeout=90)
    assert cfg.database.samefile(os.environ['DATABASE_PATH'])
    db=Database(cfg)
    engine=Agent(Planner(cfg,db.outcomes_complete),db)
    parent=None
    def ask(q):
        global parent
        r=engine.ask(q,parent)
        had_parent=bool(parent)
        parent=r['turno']
        return dict(state=r['estado'],answer=r['resposta'],choices=r['opcoes'],result=r['consulta'],context=r['contexto'],history_used=had_parent)
else:
    from openai.resources.chat.completions import Completions
    original=Completions.create
    def create(self,**kw):
        assert kw['model']==model
        kw['reasoning_effort']='low'
        return original(self,**kw)
    Completions.create=create
    from src.agent import TextToSQLAgent, Turn
    from src.db import Database
    engine=TextToSQLAgent(db=Database(os.environ['DATABASE_PATH'],threads=4))
    history=[]
    def ask(q):
        result=dict(state='answered',answer='',history_used=len(history),history_turns=[t.question for t in history])
        for event in engine.ask_stream(q,history):
            kind=event['type']
            if kind=='token': result['answer']+=event['text']
            elif kind=='clarify_geography': result['state']='esclarecer'
            elif kind=='refused': result['state']='refused'
            elif kind=='failure': result.update(state='error',message=event['message'])
            elif kind in ('result','sql','assumptions','continuity'): result[kind]=event.get(kind,event)
            elif kind=='done' and (result['state']=='esclarecer' or (result.get('sql') and result.get('result'))):
                history.append(Turn(question=q,sql=result.get('sql'),clarify_geography=result['state']=='esclarecer'))
                del history[:-3]
        return result
for q in questions:
    started=perf_counter()
    result=ask(q)
    result.update(question=q,seconds=perf_counter()-started)
    print('TURN '+json.dumps(result,ensure_ascii=False,default=str),flush=True)
