from contextlib import closing
from types import SimpleNamespace
from unittest.mock import Mock

import duckdb
import pytest

from datasus.clarification import CHOICES
from datasus.service import ExpiredContext
from datasus.text_to_sql.engine import ModelTurn, TextToSQLAgent
from datasus.text_to_sql.query import QuerySession


@pytest.fixture
def database():
    with closing(duckdb.connect()) as root:
        root.execute("create table municipios as select * from (values ('MG'),('RS')) t(uf)")
        root.execute("create table staging_tmp(i int)")
        settings = SimpleNamespace(model="teste", answer_model=None, api_key="local", model_timeout=1,
                                   sql_timeout=2, display_rows=1)
        yield SimpleNamespace(root=root, settings=settings, periods={"entrada": [2020]})


def test_query_boundaries(database):
    queries = QuerySession(database, {"municipios"})
    rows = queries.run("with estados as (select uf from municipios) select * from estados order by uf", question="UFs?")
    assert rows.rows == [("MG",)] and rows.truncated
    with pytest.raises(ValueError, match="tabelas analíticas"):
        queries.run("select * from staging_tmp", question="total?")
    with pytest.raises(ValueError, match="precisão"):
        queries.run("select round(2.2) + round(3.3)", question="qual a soma?")


def test_pilot_followup_and_refusal(database, monkeypatch):
    engine = TextToSQLAgent(database.settings, database)
    try:
        plan = dict(answerable=True, esclarecer_geografia=False, assumptions=[], sql="select count(*) as n from municipios",
                    escalar=dict(coluna="n", rotulo="Municípios", unidade="contagem"))
        model = Mock(side_effect=[dict(esclarecer_geografia=True), plan,
                                  dict(esclarecer_geografia=False, answerable=False, refusal="Fora da cobertura.")])
        monkeypatch.setattr(ModelTurn, "complete", model)
        a = engine.ask("E na região Sul?")
        assert a["estado"] == "esclarecer" and a["opcoes"] == list(CHOICES)
        pending = engine.ask("sim", a["turno"])
        assert pending["turno"] == a["turno"] and model.call_count == 1
        b = engine.ask("2", a["turno"])
        assert b["consulta"]["linhas"] == [(2,)] and b["resposta"] == "Municípios: 2."
        message = model.call_args.args[2]
        assert CHOICES[1] in message and "E na região Sul?" in message
        c = engine.ask("Uma previsão?", b["turno"])
        assert c["turno"] == b["turno"] and c["estado"] == "fora"
        with pytest.raises(ExpiredContext):
            engine.ask("Continua?", "a"*32)
    finally:
        engine.client.close()
