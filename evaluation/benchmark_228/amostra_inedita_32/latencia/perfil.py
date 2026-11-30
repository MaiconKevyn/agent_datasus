"""Cronometra as etapas síncronas sem editar o agente ou seus prompts."""
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parent
bench = folder.parents[1]
sys.path.insert(0, str(bench))


def profile_one():
    import worker
    original = worker.init
    stages = defaultdict(float)

    def init():
        ask = original()
        import src.agent as agent

        def measure(owner, name):
            fn = getattr(owner, name)
            def timed(*args, **kwargs):
                start = time.perf_counter()
                try:
                    return fn(*args, **kwargs)
                finally:
                    stages[name] += time.perf_counter() - start
            setattr(owner, name, timed)

        measure(agent, "link_values")
        for name in ("generate_sql", "_execute_with_repair", "repair_sql", "synthesize"):
            measure(agent.TextToSQLAgent, name)
        return ask

    worker.init = init
    worker.main()
    print("STAGES", json.dumps(stages))


def main():
    import subprocess
    import uuid
    import hashlib
    from common import DB, PROJECTS, ROOT, MODEL, dotenv_values, read, dump
    repo = PROJECTS / "text-to-sql-chatbot"
    versions = read(folder.parent/"integridade_inicial.json")[repo.name]
    assert all(hashlib.sha256((repo/p).read_bytes()).hexdigest()==h for p,h in versions.items())
    env = {**os.environ,"OPENAI_API_KEY":dotenv_values(ROOT/".env")["OPENAI_API_KEY"],
           "BENCH_DB":str(DB),"DATABASE_PATH":str(DB),"SQL_MODEL":MODEL,"ANSWER_MODEL":MODEL,
           "QUERY_TIMEOUT_S":"120"}
    def run(item):
        data = json.dumps(dict(session=str(uuid.uuid4()), question=item["question"]))
        proc = subprocess.run([str(repo/".venv/bin/python"),__file__,"one"], cwd=repo, env=env,
                              input=data, text=True,capture_output=True,timeout=180,check=True)
        lines=proc.stdout.splitlines()
        attempt=json.loads(next(line[13:] for line in lines if line.startswith("BENCH_RESULT ")))
        stages=json.loads(next(line[7:] for line in lines if line.startswith("STAGES ")))
        return dict(id=item["id"], stages=stages, **attempt)
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(run,read(folder.parent/"amostra.json")["items"]))
    dump(folder/"perfil_text_to_sql.json",results)
    print(len(results), "perguntas cronometradas")


if __name__=="__main__":
    profile_one() if sys.argv[1:] == ["one"] else main()
