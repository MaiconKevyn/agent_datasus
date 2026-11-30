import json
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


@pytest.mark.parametrize(("sql_value", "places", "unit", "expected"), [
    ("1234.5", 3, "reais", "R$ 1.234,500 (valor nominal)"),
    ("-2.55", 1, "dias", "-2,6 dias"),
    ("41", 2, "percentual_0_100", "41,00%"),
    ("0.49", 0, "outra_no_rotulo", "0"),
    ("cast(7.89 as float)", 4, "outra_no_rotulo", "7,8900"),
])
def test_requested_precision_in_scalar_and_table(database, monkeypatch, sql_value, places, unit, expected):
    engine = TextToSQLAgent(database.settings, database)
    try:
        plan = dict(answerable=True, esclarecer_geografia=False, assumptions=[],
                    sql=f"select {sql_value} as valor",
                    escalar=dict(coluna="valor", rotulo="Medida", unidade=unit),
                    precisao_decimal=[dict(coluna="valor", casas=places)])
        model = Mock(return_value=plan)
        monkeypatch.setattr(ModelTurn, "complete", model)
        reply = engine.ask(f"Mostre a medida com {places} casas decimais.")
        assert reply["resposta"] == f"Medida: {expected}."
        result = reply["consulta"]
        assert result["linhas_formatadas"] == [[expected.removeprefix("R$ ").split()[0].removesuffix("%")]]
        assert not isinstance(result["linhas"][0][0], str)
        assert model.call_count == 1
    finally:
        engine.client.close()


def test_narrative_uses_requested_precision_only_for_selected_measures(database, monkeypatch):
    engine = TextToSQLAgent(database.settings, database)
    try:
        plan = dict(answerable=True, esclarecer_geografia=False, assumptions=[], escalar=None,
                    sql="select 2020 as ano, 1.125 as taxa, 10 as custo, null as outra",
                    precisao_decimal=[dict(coluna="taxa", casas=2), dict(coluna="custo", casas=3)])
        model = Mock(side_effect=[plan, "Em 2020, a taxa foi 1,13 e o custo foi R$ 10,000."])
        monkeypatch.setattr(ModelTurn, "complete", model)
        reply = engine.ask("Por ano, mostre a taxa com duas casas e o custo com três.")
        assert reply["consulta"]["linhas_formatadas"] == [[2020, "1,13", "10,000", None]]
        assert json.loads(model.call_args.args[2])["amostra"] == reply["consulta"]["linhas_formatadas"]
    finally:
        engine.client.close()
