"""Independent replay of stored SQL, on the real file and a diagnostic synthetic database."""
import argparse
from datetime import date
from decimal import Decimal
import json
from numbers import Number
from pathlib import Path
import re

import duckdb

from datasus.config import Settings
from .run import HERE, equivalent, save


def run_select(db, sql, args):
    stmts = db.extract_statements(sql)
    if len(stmts) != 1 or stmts[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Auditoria requer um único SELECT.")
    cursor = db.execute(sql, args)
    return [c[0] for c in cursor.description], cursor.fetchall()


def check_text(ans, columns, raw):
    table = ans["consulta"]
    ids = [columns.index(k) for k in table["colunas"]]
    if not raw or all(row[columns.index("_base")] == 0 for row in raw):
        return ans["estado"] == "sem_registros" and not table["linhas"] and "nenhum registro" in ans["resposta"].lower()
    projection = [[str(row[i]) if isinstance(row[i], date) else row[i] for i in ids] for row in raw]
    if not equivalent(table["linhas"], projection[:len(table["linhas"])], ordered=True):
        return False
    if len(table["linhas"]) != len(raw) and not table["truncado"]:
        return False
    if ans["estado"] == "insuficiente":
        return all(all(x is None for x in row) for row in projection) and "falta o valor" in ans["resposta"]
    # Match each displayed label to the independently re-executed cell, including codes with leading zeros.
    lines = ans["resposta"].splitlines()
    if len(lines) < min(5, len(projection)):
        return False
    if len(projection) == 1:
        lines = ["\n".join(lines)]
    for index, row in enumerate(projection[:5]):
        line = lines[index]
        for label, value in zip(table["rotulos"], row):
            prefix = label + ": "
            if prefix not in line:
                return False
            text = line.split(prefix,1)[1]
            if isinstance(value, Number) and not isinstance(value, bool):
                match = re.match(r"-?\d+(?:\.\d{3})*(?:,\d+)?", text)
                if not match:
                    return False
                printed = Decimal(match[0].replace(".","").replace(",","."))
                if abs(printed - Decimal(str(value))) > Decimal("0.005001"):
                    return False
            elif not text.startswith("Sem informação" if value is None else str(value)):
                return False
    return ans["estado"] == "respondido"


def audit(path, refs, real, simulated):
    data = json.loads(path.read_text())
    records = []
    for case in data["casos"]:
        if case.get("pendente"):
            continue
        ref = refs["casos"][case["id"]]
        if not ref["sql"]:
            continue
        ans = case["resposta_api"]
        t = ans["consulta"]
        record = {"id":case["id"], "semantica_contraprova": False, "fidelidade_celulas_texto": None}
        records.append(record)
        if not t:
            continue
        columns, rows = run_select(real, t["sql"], t["parametros"])
        record["fidelidade_celulas_texto"] = check_text(ans, columns, rows)
        cols, rows = run_select(simulated,t["sql"],t["parametros"])
        _, expected = run_select(simulated,ref["sql"],[])
        # Published SQL exposes stable technical result keys. Column order is independent of SQL syntax.
        projected = t["colunas"]
        if len(projected) == len(ref["campos"]):
            keys = ref["campos"] if set(projected) == set(ref["campos"]) else projected
            reordered = [[row[cols.index(k)] for k in keys] for row in rows]
            record["semantica_contraprova"] = equivalent(reordered,expected,ref["ordenado"])
    summary = {}
    for key in ("semantica_contraprova","fidelidade_celulas_texto"):
        observed = [row[key] for row in records if row[key] is not None]
        summary[key] = {"acertos":sum(observed), "n":len(observed)}
    return {"casos":records,"resumo":summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rodadas", type=Path, nargs="+")
    parser.add_argument("--saida",type=Path,required=True)
    args = parser.parse_args()
    truth = json.loads((HERE / "referencias.json").read_text())
    with duckdb.connect(str(Settings.load().database),read_only=True,config={"enable_external_access":"false","threads":"4"}) as real:
        with duckdb.connect(config={"enable_external_access":"false"}) as sim:
            sim.execute((HERE / "contraprova.sql").read_text())
            save(args.saida,{p.name:audit(p,truth,real,sim) for p in args.rodadas})
