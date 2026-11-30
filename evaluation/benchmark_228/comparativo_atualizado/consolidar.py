"""Consolida tentativas reais e reavalia respostas cuja referência mudou."""
import hashlib
import os
import shutil
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ["BENCH_OUT"] = str(folder)
sys.path.insert(0, str(folder.parent))
from common import connection, execute, read, dump
from run import SYSTEMS
from score import grade
from report import generate


def main():
    previous = folder.parent / "results"
    latest = folder.parent / "reteste_fontes_rankings_entrega"
    original, revised = [read(src / "amostra.json")["items"] for src in (previous, latest)]
    assert len(original) == len(revised) == 100
    assert [(g["id"], g["question"]) for g in original] == [(g["id"], g["question"]) for g in revised]
    assert (previous / "database.sha256").read_bytes() == (latest / "database.sha256").read_bytes()
    changed = {b["id"] for a, b in zip(original, revised) if a != b}
    assert changed == {"GT051"}
    with connection() as con:
        for item in revised:
            if item["id"] in changed:
                result = execute(con, item["sql"])
                assert result["ok"] and list(map(list, result["rows"])) == item["expected"]["rows"]
    shutil.copyfile(latest / "amostra.json", folder / "amostra.json")
    for system in SYSTEMS:
        source = latest if system == "agent_datasus" else previous
        attempts = folder / "attempts" / system
        attempts.parent.mkdir(exist_ok=True)
        if not attempts.is_symlink():
            attempts.symlink_to(os.path.relpath(source / "attempts" / system, attempts.parent))
        scores = folder / "scores" / system
        scores.mkdir(parents=True, exist_ok=True)
        for item in revised:
            name = item["id"] + ".json"
            attempt = read(attempts / name)
            assert attempt["question"] == item["question"]
            assert all(c["model"] == "gpt-6-luna" and (c.get("http") != 200 or c.get("served_model") == c["model"]) for c in attempt["calls"] or [])
            if system != "agent_datasus" and item["id"] in changed:
                grade((system, item))
            else:
                shutil.copyfile(source / "scores" / system / name, scores / name)
    generate()
    dump(folder / "procedencia.json", {
        "amostra_sha256": hashlib.sha256((folder / "amostra.json").read_bytes()).hexdigest(),
        "banco_sha256": (latest / "database.sha256").read_text().split()[0],
        "origens": {s: (latest if s == "agent_datasus" else previous).name for s in SYSTEMS},
        "referencias_modificadas": sorted(changed),
        "respostas_reavaliadas": {s: sorted(changed) for s in SYSTEMS if s != "agent_datasus"}
    })


if __name__ == "__main__":
    main()
