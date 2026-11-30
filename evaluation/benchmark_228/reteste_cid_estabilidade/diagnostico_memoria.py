"""Contraprova isolada em leitura, usando SQL de referência com espaço temporário limitado."""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Timer
from time import perf_counter

import duckdb

out = Path(__file__).resolve().parent
database = out.parents[3] / "databases/sihrd9.duckdb"
items = {x["id"]: x for x in json.loads((out / "amostra.json").read_text())["items"]}
results = {}
for key in ["GT068", "GT081", "GT227"]:
    g = items[key]
    with TemporaryDirectory(prefix="sih-spill-probe-") as scratch, closing(duckdb.connect(str(database), read_only=True, config={
        "memory_limit":"2GB", "threads":4, "temp_directory":scratch, "max_temp_directory_size":"8GB",
        })) as db:
        db.execute("SET enable_external_access=false")
        timer = Timer(120, db.interrupt)
        t = perf_counter()
        timer.start()
        try:
            values = db.execute(g["sql"]).fetchall()
            results[key] = dict(linhas=len(values), referencia_igual=sorted(map(str, map(list,values))) ==
                                sorted(map(str,g["expected"]["rows"])))
        except duckdb.Error as exc:
            results[key] = dict(erro=type(exc).__name__,mensagem=str(exc)[:180])
        finally:
            timer.cancel()
            timer.join()
            results[key]["segundos"] = round(perf_counter()-t,2)
            (out/"contraprova_memoria.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
