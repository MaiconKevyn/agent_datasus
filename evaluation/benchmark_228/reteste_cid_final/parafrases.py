"""Checks the intended meaning through new sessions. Input to each worker is question only."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

out = Path(__file__).resolve().parent / "parafrases"
os.environ["BENCH_OUT"] = str(out)
sys.path.insert(0, str(out.parents[1]))
from common import connection, dump, read
from run import run

cases = {
    "abreviatura": "Qual o número de internações em que o diagnóstico principal foi AVC não especificado?",
    "termo_com_periodo": "Em 2019, quantas admissões tiveram acidente vascular cerebral inespecífico como diagnóstico principal? Use o ano da entrada.",
    "fora_da_base": "Quais medicamentos foram prescritos a pacientes com AVC inespecífico durante a internação?",
}
system = "agent_datasus"
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run, [(system, {"id": k, "question": q}) for k, q in cases.items()]))
    with connection() as db:
        expected = db.execute("SELECT count(*), count(*) filter (where year(DT_INTER)=2019) "
                              "FROM internacao WHERE upper(left(DIAG_PRINC, 3))='I64'").fetchone()
    results = {}
    for i, (key, question) in enumerate(cases.items()):
        a = read(out / "attempts" / system / (key + ".json"))
        ok = (a["rows"] == [[expected[i]]] and f"{expected[i]:,}".replace(",", ".") in a["answer"]
              if i < 2 else a["kind"] == "unanswered")
        results[key] = {"pergunta": question, "resposta": a["answer"], "parametros": a.get("params"),
                        "referencia": expected[i] if i < 2 else "Prescrições indisponíveis", "passou": ok}
    dump(out / "verificacao.json", results)
