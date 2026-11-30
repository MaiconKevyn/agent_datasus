import json
import os
import time
from pathlib import Path
from threading import Timer

import duckdb
from dotenv import dotenv_values
from openai import OpenAI

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('BENCH_OUT', HERE / 'results')).resolve()
ROOT = HERE.parents[1]
PROJECTS = ROOT.parent
DB = Path(os.environ.get('BENCH_DB', PROJECTS / 'databases/sihrd9.duckdb')).resolve()
MODEL = 'gpt-6-luna'
SOURCE = PROJECTS / 'text-to-sql-chatbot/eval/ground_truth_228.json'
AB = PROJECTS / 'health-system-chatbot/evaluation/benchmark_ab'

def dump(path, obj):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str, allow_nan=False))
    temp.replace(path)

def read(path):
    return json.loads(path.read_text())

def client():
    return OpenAI(api_key=dotenv_values(ROOT / '.env')['OPENAI_API_KEY'], timeout=90, max_retries=3)

def assess(system, value):
    response = client().chat.completions.create(model=MODEL, reasoning_effort='low',
        response_format={'type':'json_object'}, messages=[{'role':'system','content':system},
        {'role':'user','content':json.dumps(value, ensure_ascii=False, default=str)}])
    if response.model != MODEL:
        raise RuntimeError(f'Model mismatch {response.model}')
    return json.loads(response.choices[0].message.content)

def connection():
    return duckdb.connect(str(DB), read_only=True, config={'enable_external_access':'false','threads':4,'memory_limit':'6GB','max_temp_directory_size':'6GB'})

def execute(con, sql, params=None):
    start = time.monotonic()
    timer = Timer(180, con.interrupt)
    try:
        if len(st := con.extract_statements(sql)) != 1 or st[0].type.name != 'SELECT':
            raise ValueError('Expected one read-only SELECT')
        timer.start()
        cur = con.execute(sql, params or [])
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(30001)
        return dict(ok=True, columns=cols, rows=rows[:30000], truncated=len(rows)>30000,seconds=time.monotonic()-start)
    except Exception as exc:
        return dict(ok=False,error=str(exc)[:800],seconds=time.monotonic()-start)
    finally:
        timer.cancel()
        if timer.ident is not None:
            timer.join()

