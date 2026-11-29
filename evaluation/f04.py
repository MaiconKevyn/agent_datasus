"""Repetições independentes pela rota de chat, com modelo real e referências por faixa de datas."""
import argparse
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from datasus.api import app
from .cases import FINAL
from .run import save


@dataclass(frozen=True)
class Scenario:
    name: str
    question: str
    years: tuple = (2019, 2021)
    axis: str = "entrada"
    clarify: bool = False

TARGET = [
    Scenario("original", next(c.pergunta for c in FINAL if c.id == "F04")),
    Scenario("quantas", "Quantas internações começaram em 2019 e quantas em 2021?"),
    Scenario("aih", "Quero dois totais de AIHs por ano de admissão: um para 2019 e outro para 2021."),
    Scenario("inverso", "Mostre lado a lado as internações registradas por ano de entrada, em 2021 e em 2019."),
    Scenario("curta", "Internações em 2019 versus 2021: quantas em cada ano?"),
    Scenario("tabela", "Monte uma tabela da quantidade de internações para os anos de 2019 e 2021."),
]
CONTROLS = [
    Scenario("outros_anos", "Separe o número de internações iniciadas em 2014, 2016 e 2018 por ano.", (2014, 2016, 2018)),
    Scenario("intervalo", "Quantas AIHs deram entrada a cada ano de 2019 até 2021, inclusive?", (2019, 2020, 2021)),
    Scenario("saida", "Quantas AIHs tiveram saída em 2019 e quantas em 2021?", axis="saida"),
    Scenario("lugar_ambiguo", "Quantas internações houve na Bahia em 2019 e em 2021, por ano?", clarify=True),
]


def reference(db, s):
    if s.clarify:
        return []
    col = {"entrada": "DT_INTER", "saida": "DT_SAIDA"}[s.axis]
    sql = f"SELECT count(N_AIH) FROM internacao WHERE {col} >= ? AND {col} < ?"
    return [[y, db.execute(sql, [date(y,1,1), date(y+1,1,1)]).fetchone()[0]] for y in s.years]


def matches(s, answer, expected):
    if s.clarify:
        message = answer["resposta"].lower()
        return (answer["estado"] == "esclarecer" and answer["consulta"] is None
                and "resid" in message and any(t in message for t in ("hosp","internaç","estabelecimento")))
    q = answer["consulta"]
    if answer["estado"] != "respondido" or not q or q["truncado"] or q["colunas"] != ["ano_" + s.axis, "aihs"]:
        return False
    lines = answer["resposta"].splitlines()
    return sorted(q["linhas"]) == expected and all(
        any(str(year) in line and f"{count:,}".replace(",", ".") in line for line in lines)
        for year, count in expected
    )


def run(repeats, controls, out):
    with TestClient(app) as client, closing(app.state.agent.db.root.cursor()) as conn:
        agent = app.state.agent
        results = {"modelo": agent.planner.model, "referencias": {}, "execucoes": []}
        scenarios = TARGET + CONTROLS
        for s in scenarios:
            results["referencias"][s.name] = {"pergunta":s.question, "linhas":reference(conn,s)}
        plan_call, execute = agent.planner.plan, agent.db.execute
        trace = []

        def record_plan(*args, **kwargs):
            p = plan_call(*args, **kwargs)
            trace.append({"plano": p.model_dump()})
            return p

        def record_query(p):
            try:
                return execute(p)
            except ValueError as e:
                trace[-1]["validacao"] = str(e)
                raise

        with patch.object(agent.planner, "plan", record_plan), patch.object(agent.db, "execute", record_query):
            for i in range(max(repeats,controls)):
                for s in scenarios:
                    if i >= (repeats if s in TARGET else controls):
                        continue
                    trace = []
                    response = client.post("/api/chat",json={"pergunta":s.question})
                    response.raise_for_status()
                    a = response.json()
                    ok = matches(s,a,results["referencias"][s.name]["linhas"])
                    results["execucoes"].append({"caso":s.name,"n":i+1,"correto":ok,
                        "estado":a["estado"],"resposta":a["resposta"],"tentativas":trace,
                        "chamadas":a["metricas"]["chamadas"], "consulta":a["consulta"]})
                    print(s.name,i+1,ok,[(t["plano"]["acao"],t.get("validacao","")) for t in trace],flush=True)
                    save(out,results)
        totals = Counter(r["correto"] for r in results["execucoes"])
        results["acertos"], results["n"] = totals[True],sum(totals.values())
        save(out,results)
        return totals[False] == 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repeticoes",type=int,default=5)
    cli.add_argument("--controles",type=int,default=2)
    cli.add_argument("--saida",type=Path,required=True)
    options = cli.parse_args()
    raise SystemExit(0 if run(options.repeticoes,options.controles,options.saida) else 1)
