"""Repetição pareada em diretório próprio. Uma sessão nova por pergunta."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ["BENCH_OUT"] = str(folder)
sys.path.insert(0, str(folder.parent))
from run import run
from common import read
from score import grade
import grounding
import adjudicate
import reconcile_answers

if __name__ == "__main__":
    items = read(folder / "amostra.json")["items"]
    assert len(items) == len({x["id"] for x in items}) == 100
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, [("agent_datasus", item) for item in items]))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(grade, [("agent_datasus", item) for item in items]))
    adjudicate.main()
    grounding.main()
    reconcile_answers.main()
