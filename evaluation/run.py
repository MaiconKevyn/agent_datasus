"""Run from repo root. References need no LLM call; the live run uses the local HTTP API."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
from time import perf_counter
from urllib import request

import duckdb

from datasus.config import Settings
from .cases import DEV, FINAL, RESERVE

HERE = Path(__file__).parent


def save(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2, default=str, allow_nan=False) + "\n")


def snapshot(path):
    with path.open("rb") as src:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(src, "sha256").hexdigest()}


def equal(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, int) and isinstance(b, int):
            return a == b
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6)
    return a == b


def equivalent(left, right, ordered=False):
    if len(left) != len(right):
        return False
    def key(row):
        return tuple((x is not None, x) for x in row)
    if not ordered:
        left, right = sorted(left, key=key), sorted(right, key=key)
    return all(len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b)) for a, b in zip(left, right))


def references():
    path = Settings.load().database
    evidence = {"banco": snapshot(path), "duckdb": duckdb.__version__, "casos": {}}
    with duckdb.connect(str(path), read_only=True) as db:
        for case in DEV + FINAL + RESERVE:
            entry = asdict(case)
            if case.sql:
                a = db.execute(case.sql).fetchall()
                b = db.execute(case.alternativa).fetchall()
                entry.update(resultado=a, verificacao=b, validado=equivalent(a, b, case.ordenado),
                             metodo="Duas consultas independentes no mesmo extrato; comparar células e cardinalidade.")
            else:
                entry.update(validado=True, metodo="Revisão da premissa contra as chaves, campos e limites descritos em docs/base.md.")
                if case.id == "F18":
                    years = [y for y, in db.execute("select distinct nu_ano from socioeconomico order by 1").fetchall()]
                    entry.update(verificacao=years, validado=2023 not in years)
            evidence["casos"][case.id] = entry
            print(case.id, "validado" if entry["validado"] else "pendente", flush=True)
    save(HERE / "referencias.json", evidence)


def http(url, body=None):
    req = request.Request(url, None if body is None else json.dumps(body).encode(), {"Content-Type":"application/json"})
    with request.urlopen(req, timeout=100) as res:
        return json.load(res)


def score(case, entry, answer, db):
    status = answer["estado"]
    details = answer["consulta"]
    sql_match = None
    if case.sql:
        sql_match = False
        if details and not details["truncado"] and len(details["colunas"]) == len(case.campos):
            # Run only the application's compiled SELECT in a restricted read-only connection.
            statement = db.extract_statements(details["sql"])
            if len(statement) != 1 or statement[0].type != duckdb.StatementType.SELECT:
                raise ValueError("SQL fora do contrato analítico.")
            cursor = db.execute(details["sql"], details["parametros"])
            columns = [column[0] for column in cursor.description]
            keys = case.campos if set(details["colunas"]) == set(case.campos) else details["colunas"]
            positions = [columns.index(key) for key in keys]
            observed = [[row[i] for i in positions] for row in cursor.fetchall()]
            sql_match = equivalent(entry["resultado"], observed, case.ordenado)
    uncertainty = None
    if case.estado != "respondido":
        text = answer["resposta"].casefold()
        uncertainty = status == case.estado and all(any(term in text for term in group) for group in case.termos)
    return {"execucao": bool(details) if case.sql else None, "resultado_sql": sql_match,
            "estado_correto": status == case.estado, "incerteza": uncertainty}


def quantiles(values):
    ordered = sorted(values)
    def q(p):
        index = (len(ordered) - 1) * p
        lo, hi = math.floor(index), math.ceil(index)
        return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo), 2)
    return {"n": len(values), "p50": q(.5), "p95": q(.95), "media": round(mean(values),2)}


def live(split, url, out):
    truth = json.loads((HERE / "referencias.json").read_text())
    if snapshot(Settings.load().database) != truth["banco"]:
        raise SystemExit("A assinatura da base diverge das referências. Revalide o ground truth.")
    status = http(url + "/api/status")
    result = {"conjunto": split, "banco": truth["banco"], "modelo": status["modelo"], "casos": []}
    db = duckdb.connect(str(Settings.load().database), read_only=True, config={"enable_external_access":"false","threads":"4"})
    turns = {}
    for c in {"dev": DEV, "final": FINAL, "reserva": RESERVE}[split]:
        entry = truth["casos"][c.id]
        if not entry["validado"]:
            result["casos"].append({"id": c.id, "pendente": True})
            continue
        t = perf_counter()
        ans = http(url + "/api/chat", {"pergunta": c.pergunta, "turno": turns.get(c.anterior)})
        ms = round((perf_counter()-t)*1000, 2)
        turns[c.id] = ans.pop("turno")
        metrics = score(c, entry, ans, db)
        result["casos"].append({"id": c.id, "http_ms": ms, **metrics, "resposta_api": ans})
        print(c.id, ans["estado"], metrics, ms, flush=True)
        save(out, result)
    db.close()
    valid = [r for r in result["casos"] if not r.get("pendente")]
    summary = {}
    for key in ("execucao", "resultado_sql", "incerteza", "estado_correto"):
        scores = [r[key] for r in valid if r[key] is not None]
        summary[key] = {"acertos": sum(scores), "n": len(scores)}
    if valid:
        summary["http_ms"] = quantiles([r["http_ms"] for r in valid])
        for key in ("modelo_ms","sql_ms","app_ms","chamadas"):
            summary[key] = quantiles([r["resposta_api"]["metricas"][key] for r in valid])
    result["resumo"] = summary
    save(out, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acao", choices=["referencias", "dev", "final", "reserva"])
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    if args.acao == "referencias":
        references()
    else:
        live(args.acao, args.url.rstrip("/"), args.saida or HERE / f"{args.acao}.json")
