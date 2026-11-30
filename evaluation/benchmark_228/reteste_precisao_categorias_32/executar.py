"""Congela as referências, executa o protocolo comum e verifica a integridade das quatro versões."""
import csv
import hashlib
import os
import random
import re
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ["BENCH_OUT"] = str(folder)
sys.path.insert(0, str(folder.parent))
from common import DB, PROJECTS, connection, dump, execute, read
from run import SYSTEMS, provenance, run
from score import grade
import adjudicate
import grounding
import reconcile_answers


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files_runtime(repo):
    for sub in ("src", "datasus", "knowledge", "docs", "tests", "scripts"):
        for p in sorted((repo/sub).rglob("*")):
            if p.is_file() and p.suffix in {".py", ".md", ".json", ".jsonl", ".yaml", ".yml", ".txt", ".csv", ".js"} and "__pycache__" not in p.parts:
                yield p


def prepare():
    import shutil
    previous = folder.parent / "reteste_escalar_planejamento_32"
    original = read(previous / "congelamento.json")
    for filename in ("amostra.json", "perguntas.tsv", "contraprova.json", "banco.sha256"):
        shutil.copyfile(previous / filename, folder / filename)
    assert digest(folder/"amostra.json")==original["amostra"]
    assert DB.stat().st_mtime_ns==original["banco_mtime_ns"]
    current = {s:{str(p.relative_to(PROJECTS/s)):digest(p) for p in files_runtime(PROJECTS/s)} for s in SYSTEMS}
    old = read(previous/"integridade_inicial.json")
    for s in ("health-system-chatbot","agent-txt2sql-langgraph"):
        assert current[s] == old[s]
    dump(folder/"integridade_inicial.json",current)
    provenance()
    dump(folder/"congelamento.json",dict(original,integridade_inicial=digest(folder/"integridade_inicial.json")))
    print("Amostra e código congelados",flush=True)


def main():
    freeze = folder/"congelamento.json"
    if not freeze.exists():
        prepare()
    frozen = read(freeze)
    assert digest(folder/"amostra.json") == frozen["amostra"] and digest(folder/"perguntas.tsv") == frozen["fonte"]
    items = read(folder/"amostra.json")["items"]
    order = list(items)
    random.Random(frozen["seed_ordem"]).shuffle(order)
    targets = ("agent_datasus", "text-to-sql-chatbot")
    jobs = [(s, g) for i, g in enumerate(order) for s in SYSTEMS[i%4:]+SYSTEMS[:i%4] if s in targets]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run,jobs))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(grade,jobs))
    adjudicate.main()
    grounding.main()
    reconcile_answers.main()
    before = read(folder/"integridade_inicial.json")
    assert digest(folder/"integridade_inicial.json")==frozen["integridade_inicial"]
    for s in SYSTEMS:
        directory=PROJECTS/s
        assert {str(p.relative_to(directory)):digest(p) for p in files_runtime(directory)}==before[s]
        if s not in targets:
            continue
        for stage in ("scores","attempts"):
            assert {p.stem for p in (folder/stage/s).glob("*.json")}=={g["id"] for g in items}
        for g in items:
            a=read(folder/"attempts"/s/(g["id"]+".json"))
            assert a["question"]==g["question"]
            for call in a.get("calls") or []:
                assert call["model"]=="gpt-6-luna" and (call.get("http")!=200 or call["served_model"]=="gpt-6-luna")
    assert DB.stat().st_size==frozen["banco_bytes"] and DB.stat().st_mtime_ns==frozen["banco_mtime_ns"]
    print("64 tentativas e pareceres completos; snapshots e banco conferidos.", flush=True)


if __name__=="__main__":
    main()
