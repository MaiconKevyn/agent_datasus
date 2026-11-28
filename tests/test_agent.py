from dataclasses import replace

import duckdb
from fastapi.testclient import TestClient
import pytest
from openai import APIConnectionError
import httpx

from datasus.api import app
from datasus.config import Settings
from datasus.database import Database, validate_read
from datasus.plan import Filter, InvalidPlan, Plan, compile_plan
from datasus.service import Agent


def plan(**changes):
    fields = dict(acao="consultar", fonte="internacoes", medidas=["aihs"], grupos=[], filtros=[],
                  mensagem="", ordenar="", decrescente=False, top=0)
    return Plan(**(fields | changes))


class Script:
    def __init__(self, *items):
        self.items = iter(items)
        self.inputs = []

    def plan(self, question, history, correction):
        self.inputs.append((question, history, correction))
        item = next(self.items)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "dados.duckdb"
    with duckdb.connect(str(path)) as conn:
        conn.execute("create table internacao (N_AIH int primary key, DT_INTER date, DT_SAIDA date, MORTE boolean, DIAS_PERM smallint, MUNIC_RES int)")
        conn.execute("insert into internacao values (1,'2020-01-03','2020-01-06',false,3,111111),(2,'2020-02-03','2020-02-05',false,2,222222),(3,'2021-01-01','2021-01-02',true,1,111111)")
        conn.execute("create table socioeconomico (NU_ANO smallint, QT_LEITOS_SUS int, CO_MUNICIPIO_6D int)")
        conn.execute("insert into socioeconomico values (2020,null,111111),(2021,3,222222)")
        conn.execute("create table municipios (NO_MUNICIPIO varchar, SG_UF varchar, CO_MUNICIPIO_6D int)")
        conn.execute("insert into municipios values ('Cidade','RS',111111),('Cidade','SC',222222)")
    database = Database(Settings(path, "local-test", "local-test", display_rows=1))
    yield database
    database.close()


def filt(campo, *valores, op="igual"):
    return Filter(campo=campo, op=op, valores=list(valores))


def test_read_only(db):
    for sql in ("CREATE TABLE nova(i int)", "SELECT 1; SELECT 2"):
        with pytest.raises(InvalidPlan):
            validate_read(db.root, sql)
    with pytest.raises(duckdb.Error):
        db.root.execute("CREATE TABLE nova(i int)")
    assert not db.root.execute("select current_setting('enable_external_access')").fetchone()[0]


def test_execution_only_uses_catalog(db):
    with pytest.raises(InvalidPlan):
        db.execute(plan(medidas=["campo_desconhecido"]))
    sql, params = compile_plan(plan(filtros=[filt("municipio_res", "Olho d'Água")]), 10)
    assert "Olho d'Água" not in sql and params == ["Olho d'Água"]


def test_total_before_limit_and_stable_group_order(db):
    p = plan(grupos=["ano_entrada"], ordenar="aihs", decrescente=True)
    res = Agent(Script(p), db).ask("Contagens anuais")
    assert res["consulta"]["linhas"] == [[2020,2]]
    assert res["consulta"]["truncado"]
    assert db.execute(plan()).rows == [(3,3)]


def test_supported_zero_no_rows_and_missing_value(db):
    plans = [plan(medidas=["obitos"], filtros=[filt("ano_entrada", "2020")]),
             plan(filtros=[filt("dias", "99")]),
             plan(fonte="indicadores", medidas=["leitos"], filtros=[filt("ano","2020")])]
    agent = Agent(Script(*plans), db)
    answers = [agent.ask("Teste") for _ in plans]
    assert [a["estado"] for a in answers] == ["respondido", "sem_registros", "insuficiente"]
    assert [a["consulta"]["linhas"] for a in answers] == [[[0]], [], [[None]]]


def test_coverage_and_place_ambiguity(db):
    agent = Agent(Script(plan(filtros=[filt("ano_entrada","2022")]), plan(filtros=[filt("municipio_res","Cidade")])), db)
    assert agent.ask("Em 2022?")["estado"] == "fora"
    ambiguous = agent.ask("Moradores de Cidade?")
    assert ambiguous["estado"] == "esclarecer" and "RS" in ambiguous["resposta"]


def test_api_followup_and_model_failure(db):
    script = Script(plan(acao="esclarecer", mensagem="Residência ou hospital?"),
                    plan(filtros=[filt("uf_res","RS")]),
                    APIConnectionError(request=httpx.Request("POST","https://example.invalid")))
    app.state.agent = Agent(script, db)
    client = TestClient(app)
    a = client.post("/api/chat",json={"pergunta":"Quantas internações no RS?"}).json()
    b = client.post("/api/chat",json={"pergunta":"De residentes.","turno":a["turno"]}).json()
    err = client.post("/api/chat",json={"pergunta":"E depois?", "turno":b["turno"]}).json()
    assert a["estado"] == "esclarecer" and b["consulta"]["linhas"] == [[2]]
    assert script.inputs[1][1][0]["observacao"] == "Residência ou hospital?"
    assert "consulta" not in script.inputs[2][1][-1]
    assert err["estado"] == "erro" and err["turno"] == b["turno"]
    assert client.post("/api/chat",json={"pergunta":"x","turno":"f"*32}).status_code == 409
    assert client.post("/api/chat",json={"pergunta":" "}).status_code == 422


def test_invalid_plan_retry_once(db):
    invalid = plan(medidas=["inexistente"])
    script = Script(invalid, plan(), invalid, invalid)
    agent = Agent(script, db)
    assert agent.ask("Total?")["metricas"]["chamadas"] == 2
    assert script.inputs[1][-1]["motivo"]
    a = agent.ask("Total?")
    assert a["estado"] == "erro" and a["metricas"]["chamadas"] == 2


def test_database_error_is_not_empty(db):
    result = Agent(Script(plan(grupos=["especialidade"])), db).ask("Total por especialidade?")
    assert result["estado"] == "erro" and result["consulta"] is None


def test_indicators_cannot_accumulate_stocks_across_years(db):
    with pytest.raises(InvalidPlan):
        db.execute(plan(fonte="indicadores", medidas=["leitos"]))


def test_timeout_interrupts_query(db):
    db.settings = replace(db.settings, sql_timeout=.001)
    # Delay the fixture's aggregation via a local, synthetic SQL expression.
    from datasus.catalog import AIH, METRICS, Item
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(METRICS[AIH], "lento", Item("Teste", "(SELECT sum(sqrt(i)) FROM range(100000000) r(i))"))
        a = Agent(Script(plan(medidas=["lento"])), db).ask("Teste de prazo")
    assert a["estado"] == "erro" and "tempo" in a["resposta"]
    assert db.execute(plan()).rows[0][0] == 3


def test_month_predicates_include_leap_day_and_keep_date_column_unwrapped(db):
    from datetime import date
    p = plan(filtros=[filt("mes_saida","2020-02","2020-03",op="em")])
    result = db.execute(p)
    assert result.parameters == [date(2020,2,1), date(2020,2,29), date(2020,3,1), date(2020,3,31)]
    assert result.rows == [(1,1)]
    context = Agent(Script(p),db).ask("Pelo mês da saída")["contexto"]
    assert any("(saida)" in row for row in context)


def test_municipal_group_keeps_homonyms_separate(db):
    with pytest.raises(InvalidPlan, match="homônimos"):
        db.execute(plan(grupos=["municipio_res"]))
    result = db.execute(plan(grupos=["municipio_res","uf_res"]))
    assert result.truncated and result.rows[0][:3] == ("Cidade","RS",2)
