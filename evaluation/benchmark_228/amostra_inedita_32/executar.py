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


def normalize(value):
    flat = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in flat if not unicodedata.combining(c))))


def add_questions(node, dest):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("question", "pergunta", "question_pt") and isinstance(v, str):
                dest.add(normalize(v))
            elif isinstance(v, (dict, list)):
                add_questions(v, dest)
    elif isinstance(node, list):
        for v in node:
            add_questions(v, dest)


def files_runtime(repo):
    for sub in ("src", "datasus", "knowledge", "docs", "tests", "scripts"):
        for p in sorted((repo/sub).rglob("*")):
            if p.is_file() and p.suffix in {".py", ".md", ".json", ".jsonl", ".yaml", ".yml", ".txt", ".csv", ".js"} and "__pycache__" not in p.parts:
                yield p


def prepare():
    source = folder / "perguntas.tsv"
    previous = set()
    for path in sorted(folder.parent.rglob("amostra.json")):
        if folder not in path.parents:
            add_questions(read(path), previous)
    for name in ("ground_truth_228.json", "gt_sihrd9.jsonl"):
        p = folder.parent/"results"/"inputs"/name
        add_questions(read(p) if p.suffix == ".json" else [__import__("json").loads(s) for s in p.read_text().splitlines() if s], previous)
    for p in folder.parent.glob("*/controles/attempts/agent_datasus/*.json"):
        add_questions(read(p), previous)
    entries = list(csv.DictReader(source.open(), delimiter="\t"))
    normalized = [normalize(r["pergunta"]) for r in entries]
    assert len(entries) == len(set(normalized)) == 32
    assert set(Counter(r["categoria"] for r in entries).values()) == {4}
    assert not set(normalized) & previous
    near = []
    for q in normalized:
        similarity, other = max((SequenceMatcher(None, q.split(), o.split()).ratio(), o) for o in previous)
        near.append({"similaridade_tokens":round(similarity, 3), "anterior_mais_proxima":other})
    versions = {}
    for system in SYSTEMS:
        repo = PROJECTS/system
        versions[system] = {}
        for p in files_runtime(repo):
            versions[system][str(p.relative_to(repo))] = digest(p)
            content = normalize(p.read_text(errors="replace"))
            assert all(q not in content for q in normalized), p
    dump(folder/"integridade_inicial.json", versions)
    dump(folder/"controle_exposicao.json", {"perguntas_historicas_distintas":len(previous),
         "iguais_apos_normalizacao":0, "coincidencias_literais_arquivos_dos_agentes":0,
         "vizinhos":dict(zip((f"NI{i:02}" for i in range(1,33)),near))})
    with connection() as c:
        assert c.execute("select no_municipio from municipios where co_municipio_6d in (130260,410690,500270) order by co_municipio_6d").fetchall() == [('Manaus',),('Curitiba',),('Campo Grande',)]
        items = []
        for i, r in enumerate(entries, 1):
            g = execute(c, r["sql"])
            assert g["ok"] and not g["truncated"] and g["rows"], (i,g)
            items.append(dict(id=f"NI{i:02}",question=r["pergunta"],category=r["categoria"],difficulty=r["dificuldade"],
                              sql=r["sql"],expected=g))
    dump(folder/"amostra.json",dict(items=items))
    provenance()
    dump(folder/"congelamento.json",dict(amostra=digest(folder/"amostra.json"),fonte=digest(source),
         integridade_inicial=digest(folder/"integridade_inicial.json"),banco=str(DB),banco_bytes=DB.stat().st_size,
         banco_mtime_ns=DB.stat().st_mtime_ns,seed_ordem=75421))
    print("Amostra e versoes congeladas", flush=True)


def main():
    freeze = folder/"congelamento.json"
    if not freeze.exists():
        prepare()
    frozen = read(freeze)
    assert digest(folder/"amostra.json") == frozen["amostra"] and digest(folder/"perguntas.tsv") == frozen["fonte"]
    items = read(folder/"amostra.json")["items"]
    order = list(items)
    random.Random(frozen["seed_ordem"]).shuffle(order)
    jobs = [(s, g) for i, g in enumerate(order) for s in SYSTEMS[i%4:]+SYSTEMS[:i%4]]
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
        for stage in ("scores","attempts"):
            assert {p.stem for p in (folder/stage/s).glob("*.json")}=={g["id"] for g in items}
        for g in items:
            a=read(folder/"attempts"/s/(g["id"]+".json"))
            assert a["question"]==g["question"]
            for call in a.get("calls") or []:
                assert call["model"]=="gpt-6-luna" and (call.get("http")!=200 or call["served_model"]=="gpt-6-luna")
    assert DB.stat().st_size==frozen["banco_bytes"] and DB.stat().st_mtime_ns==frozen["banco_mtime_ns"]
    print("128 tentativas e pareceres completos; snapshots e banco conferidos.", flush=True)


if __name__=="__main__":
    main()
