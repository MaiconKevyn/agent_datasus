from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import Mock

import duckdb
from fastapi.testclient import TestClient
import pytest
from openai import APIConnectionError
import httpx

from datasus.api import app
from datasus.config import Settings
from datasus.database import Database, validate_read
from datasus.plan import Filter, InvalidPlan, Plan, compile_plan
from datasus.planner import Planner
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
        conn.execute("alter table internacao add column IDADE integer")
        conn.execute("alter table internacao add column COD_IDADE integer default 4")
        conn.execute("update internacao set IDADE = case N_AIH when 1 then 17 when 2 then 18 else 61 end")
        conn.execute("alter table internacao add column RACA_COR integer")
        conn.execute("update internacao set RACA_COR = case N_AIH when 1 then 1 when 2 then 99 else 2 end")
        conn.execute("create table raca_cor (RACA_COR integer primary key, DESCRICAO varchar)")
        conn.execute("insert into raca_cor values (1,'Branca'),(2,'Preta'),(99,'Sem informação')")
        conn.execute("create table cid(CID varchar primary key, DESCRICAO varchar)")
        conn.execute("create table socioeconomico (NU_ANO smallint, QT_LEITOS_SUS int, CO_MUNICIPIO_6D int)")
        conn.execute("insert into socioeconomico values (2020,null,111111),(2021,3,222222)")
        conn.execute("create table municipios (NO_MUNICIPIO varchar, SG_UF varchar, CO_MUNICIPIO_6D int)")
        conn.execute("insert into municipios values ('Cidade','RS',111111),('Cidade','SC',222222)")
    database = Database(Settings(path, "local-test", "local-test", display_rows=1))
    yield database
    database.close()


def filt(campo, *valores, op="igual"):
    return Filter(campo=campo, op=op, valores=list(valores))


def test_planner_refreshes_calendar_at_brasilia_new_year(db, monkeypatch):
    planner = Planner(db.settings, db.outcomes_complete)
    create = Mock()
    create.return_value.output_text = plan().model_dump_json()
    monkeypatch.setattr(planner.client.responses, "create", create)
    clock = Mock()
    monkeypatch.setattr("datasus.planner.datetime", clock)
    try:
        for hour, expected_date, window in [(2, "2026-12-31", "2022 a 2026"),
                                             (3, "2027-01-01", "2023 a 2027")]:
            instant = datetime(2027, 1, 1, hour, tzinfo=UTC)
            clock.now.side_effect = instant.astimezone
            planner.plan("Quantas mortes nos últimos 5 anos?", [])
            instructions = create.call_args.kwargs["instructions"]
            assert expected_date in instructions and window in instructions
    finally:
        planner.client.close()


def test_partial_annual_window_reports_years_present(db):
    p = plan(medidas=["obitos"], filtros=[filt("ano_saida", "2018", op="min"),
                                          filt("ano_saida", "2022", op="max")])
    result = Agent(Script(p), db).ask("Quantas mortes de 2018 a 2022?")
    assert result["consulta"]["parametros"] == [2018, 2022]
    assert result["consulta"]["linhas"] == [[1]]
    assert any("Cobertura parcial de 2018 a 2022" in line and "2020, 2021" in line
               for line in result["contexto"])


def test_read_only(db):
    for sql in ("CREATE TABLE nova(i int)", "SELECT 1; SELECT 2"):
        with pytest.raises(InvalidPlan):
            validate_read(db.root, sql)
    with pytest.raises(duckdb.Error):
        db.root.execute("CREATE TABLE nova(i int)")
    assert not db.root.execute("select current_setting('enable_external_access')").fetchone()[0]


def test_maximum_stay_uses_days_in_requested_population(db):
    query = plan(medidas=["max_dias"], filtros=[filt("ano_entrada", "2021")])
    result = Agent(Script(query), db).ask("Qual a maior permanência nas admissões de 2021?")
    assert result["consulta"]["linhas"] == [[1]]
    assert "dias" in result["resposta"]


def test_state_breakdown_combines_only_complete_counts(db):
    query = plan(grupos=["uf_res"], filtros=[filt("uf_res", "RS", "SC", op="em")])
    db.settings = replace(db.settings, display_rows=5)
    all_states = Agent(Script(query), db).ask("Quantas internações de residentes em RS e SC?")
    assert all_states["consulta"]["linhas"] == [["RS", 2], ["SC", 1]]
    assert "Total das UFs selecionadas: 3 internações." in all_states["resposta"]
    db.settings = replace(db.settings, display_rows=1)
    truncated = Agent(Script(query), db).ask("Quantas internações de residentes em RS e SC?")
    assert truncated["consulta"]["truncado"] and "Total das UFs" not in truncated["resposta"]


def test_scalar_plan_for_selected_states_preserves_both_readings(db):
    query = plan(filtros=[filt("uf_res", "SC", "RS", op="em")])
    db.settings = replace(db.settings, display_rows=5)
    agent = Agent(Script(query, query), db)
    detailed = agent.ask("Quantas internações de residentes em SC e RS?")
    assert detailed["consulta"]["linhas"] == [["RS", 2], ["SC", 1]]
    assert "Total das UFs selecionadas: 3" in detailed["resposta"]
    combined = agent.ask("Quero apenas o total de internações de residentes em SC e RS.")
    assert combined["consulta"]["linhas"] == [[3]]


def test_identified_race_breakdown_keeps_a_denominator_per_category(db):
    db.settings = replace(db.settings, display_rows=5)
    query = plan(grupos=["raca"], medidas=["mortalidade"], filtros=[filt("raca_identificada", "true")])
    result = Agent(Script(query), db).ask("Qual a mortalidade hospitalar em cada raça/cor informada?")
    assert result["consulta"]["linhas"] == [["Branca", 0.0], ["Preta", 100.0]]
    assert all(name in result["resposta"] for name in ("Branca", "Preta"))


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


def test_provider_schema_only_offers_catalog_identifiers():
    from datasus.catalog import BASE, FIELDS, METRICS
    from datasus.plan import planner_schema
    schema = planner_schema()
    props = schema["properties"]
    fields = set().union(*FIELDS.values())
    metrics = set().union(*METRICS.values())
    assert set(props["fonte"]["enum"]) == set(BASE) | {""}
    assert set(props["medidas"]["items"]["enum"]) == metrics
    assert set(props["grupos"]["items"]["enum"]) == fields
    assert set(schema["$defs"]["Filter"]["properties"]["campo"]["enum"]) == fields
    assert set(props["ordenar"]["enum"]) == fields | metrics | {""}
    assert "aihs" in metrics and "aih s" not in metrics and "aih\u00ads" not in metrics


def test_false_place_clarification_is_replanned(db):
    script = Script(plan(acao="esclarecer_local", mensagem="Bahia"), plan(grupos=["ano_entrada"]))
    a = Agent(script, db).ask("Qual a contagem de AIHs por ano?")
    assert a["estado"] == "respondido" and a["opcoes"] == []
    assert "lugar citado literalmente" in script.inputs[1][2]["motivo"]


def test_geographic_choice_survives_yes_and_unrelated_previous_topic(db):
    script = Script(plan(acao="fora", mensagem="Sem cobertura de prescrições."),
                    plan(acao="esclarecer_local", mensagem="RS"),
                    plan(filtros=[filt("uf_res","RS")]))
    agent = Agent(script, db)
    old = agent.ask("Quais as prescrições?")
    question = "Quantas internações houve no RS?"
    a = agent.ask(question, old["turno"])
    assert a["estado"] == "esclarecer" and len(a["opcoes"]) == 2
    for _ in range(4):
        b = agent.ask("Sim!", a["turno"])
        assert b["turno"] == a["turno"] and b["metricas"]["chamadas"] == 0
        assert b["consulta"] is None and b["opcoes"] == a["opcoes"]
    result = agent.ask("1", b["turno"])
    assert result["estado"] == "respondido" and result["consulta"]["linhas"] == [[2]]
    resolved_question = script.inputs[-1][0]
    assert question in resolved_question and "Local de residência" in resolved_question
    assert len(script.inputs) == 3


def test_hospital_choice_requires_hospital_filter_and_can_switch_topic(db):
    script = Script(plan(acao="esclarecer_local", mensagem="SC"),plan(filtros=[filt("uf_res","SC")]),
                    plan(filtros=[filt("uf_res","SC")]),plan())
    agent = Agent(script, db)
    a = agent.ask("Quantas AIHs em SC?")
    b = agent.ask("2",a["turno"])
    assert b["estado"] == "erro" and b["turno"] == a["turno"]
    assert "Local do hospital" in script.inputs[2][2]["motivo"]
    other = agent.ask("Agora quero todas as AIHs da base inteira.",a["turno"])
    assert other["consulta"]["linhas"] == [[3]] and other["opcoes"] == []


def test_diagnosis_names_preserve_each_code_count_and_unknowns():
    from datasus.cid10 import DiagnosisNames
    from datasus.database import Result
    from datasus.render import render
    names = DiagnosisNames({"A001":"Nome completo", "A002":"Nome completo"}, {"X123":"Rótulo local"})
    p = plan(grupos=["cid_principal"], medidas=["obitos"], ordenar="obitos", decrescente=True, top=5)
    rows = [("A001",4,7),("A002",3,4),("X123",2,3),("Z999",1,1)]
    r = Result("SELECT ...", [], ["cid_principal","obitos","_base"], rows, False)
    estado, answer, context, table = render(p,r,{"entrada":[2020]},names)
    assert estado == "respondido" and table["linhas"] == [[code,count] for code,count,_ in rows]
    assert "A001 (Nome completo)" in answer and "A002 (Nome completo)" in answer
    assert "X123 (Rótulo local)" in answer and "Z999 (Descrição indisponível)" in answer
    assert "abreviado" in table["diagnosticos"]["X123"]["fonte"]
    assert any("causa do óbito" in line for line in context)


def test_cid_filter_only_annotates_exact_codes():
    from datasus.cid10 import DiagnosisNames
    from datasus.database import Result
    from datasus.render import render
    names = DiagnosisNames({"J189":"Pneumonia não especificada"}, {})
    r = Result("SELECT ...", [], ["aihs","_base"], [(9,9)], False)
    p = plan(filtros=[filt("cid_principal","J189")])
    _, _, context, table = render(p,r,{"entrada":[2020]},names)
    assert any("J189 (Pneumonia não especificada)" in c for c in context)
    assert table["linhas"] == [[9]]
    p = plan(filtros=[filt("cid_principal","J18",op="prefixo")])
    _, _, _, table = render(p,r,{"entrada":[2020]},names)
    assert "diagnosticos" not in table


def test_regrouping_keeps_chosen_geography_until_an_explicit_change(db):
    from datasus.clarification import keep_confirmed_scope, scope_from
    scope = scope_from(plan(filtros=[filt("uf_res", "RS")]))
    regroup = plan(grupos=["ano_entrada"])
    result, keep = keep_confirmed_scope(scope, "E por ano?", regroup)
    assert result.filtros == [filt("uf_res","RS")] and keep == scope
    national = plan(grupos=["ano_entrada"], mudanca_de_local="Brasil inteiro")
    result, keep = keep_confirmed_scope(scope, "Agora para o Brasil inteiro por ano.", national)
    assert not result.filtros and keep is None
    other = plan(medidas=["media_dias"])
    result, keep = keep_confirmed_scope(scope,"Qual é a permanência média?",other)
    assert not result.filtros and keep is None
    with pytest.raises(InvalidPlan):
        keep_confirmed_scope(scope,"Por ano?",national)

    new_city = plan(filtros=[filt("municipio_res", "Curitiba")])
    with pytest.raises(InvalidPlan, match="novo filtro"):
        keep_confirmed_scope(scope, "Agora sobre Curitiba", new_city)


def test_recurring_month_and_year_complement(db):
    january = filt("mes_civil_entrada", "1")
    outside = filt("ano_entrada", "2019", "2020", op="fora_intervalo")
    assert db.execute(plan(filtros=[january])).rows == [(2, 2)]
    assert db.execute(plan(filtros=[january, outside])).rows == [(1, 1)]
    for invalid in [filt("mes_civil_saida", "13"), filt("ano_saida", "2020", "2019", op="fora_intervalo"),
                    filt("dias", "0", "1", op="fora_intervalo")]:
        with pytest.raises(InvalidPlan):
            db.execute(plan(filtros=[invalid]))


def test_registry_count_is_independent_of_admissions_and_reports_zero(db):
    query = plan(fonte="cad_municipio", medidas=["cadastrados", "ufs_distintas"])
    result = Agent(Script(query), db).ask("Quantos municípios e UFs constam no cadastro?")
    assert result["consulta"]["linhas"] == [[2, 2]]
    assert all("Anos disponíveis" not in line for line in result["contexto"])
    missing = query.model_copy(update={"filtros": [filt("uf", "SP")]})
    assert Agent(Script(missing), db).ask("E em SP?")["consulta"]["linhas"] == [[0, 0]]


def test_registry_lookup_requires_a_single_record():
    from datasus.database import Result
    from datasus.render import render
    from datasus.cid10 import DiagnosisNames

    query = plan(fonte="cad_municipio", medidas=["latitude", "longitude"])
    with pytest.raises(InvalidPlan):
        compile_plan(query, 50)
    query = query.model_copy(update={"filtros": [filt("municipio", "Palmas")]})
    sql, args = compile_plan(query, 50)
    assert args == ["Palmas"] and "Palmas" not in sql
    for count, status in [(0, "sem_registros"), (1, "respondido"), (2, "esclarecer")]:
        result = Result(sql, args, ["latitude", "longitude", "_base"], [(-10.123456, -45.123456, count)], False)
        state, answer, _, preview = render(query, result, {}, DiagnosisNames({}, {}))
        assert state == status
        if count == 1:
            assert "-10,123456" in answer
        if count == 2:
            assert preview is None


def test_lookup_preserves_cid_subcategories_and_clarifies_ambiguous_names(db):
    from datasus.cid10 import DiagnosisNames
    from datasus.database import ScopeIssue

    db.diagnoses = DiagnosisNames({"J01": "Sinusite aguda", "J010": "Sinusite maxilar aguda"},
                                  {"J01": "Sinusite", "J010": "Sinusite"})
    for term, field, value in [("sinusíte aguda", "categoria_cid", "J01"),
                               ("Sinusite maxilar aguda", "cid_principal", "J010")]:
        resolved = db.resolve_filters(plan(filtros=[filt("diagnostico_nome", term)]))
        assert resolved.filtros == [filt(field, value)]
    for term in ["sinusite", "termo sem correspondência"]:
        with pytest.raises(ScopeIssue):
            db.execute(plan(filtros=[filt("diagnostico_nome", term)]))
    lookup = plan(fonte="cad_cid", medidas=["descricao_cadastral"], filtros=[filt("codigo", "j01.0")])
    assert compile_plan(lookup, 50)[1] == ["J010"]


def test_cid_evidence_reaches_planner_before_first_decision(db, monkeypatch):
    import json
    from datasus.cid10 import DiagnosisNames

    name = "Acidente vascular cerebral, não especificado como hemorrágico ou isquêmico"
    db.diagnoses = DiagnosisNames({"I64": name}, {})
    planner = Planner(db.settings, db.outcomes_complete)
    create = Mock()
    create.return_value.output_text = plan(acao="fora", mensagem="Procedimento indisponível.").model_dump_json()
    monkeypatch.setattr(planner.client.responses, "create", create)
    try:
        response = Agent(planner, db).ask("Quais medicamentos para pacientes com AVC não especificado?")
        payload = json.loads(create.call_args.kwargs["input"])
        assert payload["dicionario_cid"] == {"avc nao especificado": ["I64"]}
        assert "revisar" not in payload
        assert response["estado"] == "fora"
    finally:
        planner.client.close()


def test_dictionary_mentions_keep_specificity_and_ambiguity():
    from datasus.cid10 import DiagnosisNames

    names = DiagnosisNames({"J01": "Sinusite", "J010": "Sinusite maxilar aguda"},
                           {"J32": "Sinusite"})
    assert names.mentions("SINUSITE maxilar aguda e sinusite?") == {
        "sinusite maxilar aguda": ["J010"], "sinusite": ["J01", "J32"]}
    assert names.mentions("rinossinusite") == {}


def test_age_bands_preserve_boundaries_and_denominator(db):
    q = plan(grupos=["faixa_idade"], cortes_idade=[18, 60], medidas=["aihs", "percentual_aihs"])
    rows = db.execute(q.model_copy(update={"top": 0})).rows
    assert rows[0][:2] == ("0–17", 1)
    db.settings = replace(db.settings, display_rows=10)
    rows = db.execute(q).rows
    assert [row[0] for row in rows] == ["0–17", "18–59", "60+"]
    assert all(row[2] == pytest.approx(100 / 3) for row in rows)
    with pytest.raises(InvalidPlan):
        db.execute(q.model_copy(update={"cortes_idade": [60, 18]}))


def test_nested_rank_distinguishes_ties_and_minimum_group_size(db):
    db.settings = replace(db.settings, display_rows=10)
    q = plan(grupos=["ano_entrada", "dias"], ordenar="aihs", decrescente=True,
             top=1, top_por=["ano_entrada"], incluir_empates=True)
    assert [r[:3] for r in db.execute(q).rows] == [(2020, 2, 1), (2020, 3, 1), (2021, 1, 1)]
    assert len(db.execute(q.model_copy(update={"incluir_empates": False})).rows) == 2
    assert db.execute(q.model_copy(update={"minimo_aihs": 2})).rows == []
    with pytest.raises(InvalidPlan):
        db.execute(q.model_copy(update={"top_por": ["uf_res"]}))


def test_dotted_cids_and_bed_codes_resolve_before_filtering(db):
    q = plan(filtros=[filt("cid_principal", "b34.2", "J01.0", op="em"),
                      filt("especialidade", "2")])
    filters = db.resolve_filters(q).filtros
    assert filters == [filt("cid_principal", "B342", "J010", op="em"), filt("codigo_leito", "2")]
    mixed = plan(filtros=[filt("especialidade", "2", "Psiquiatria", op="em")])
    assert db.resolve_filters(mixed).filtros == [filt("especialidade", "Obstétrico", "Psiquiatria", op="em")]


def test_public_agent_disambiguates_groups_and_calculates_partition_shares(db):
    db.settings = replace(db.settings, display_rows=10)
    q = plan(grupos=["municipio_res"])
    a = Agent(Script(q), db).ask("Quantas internações por município de residência?")
    assert a["consulta"]["linhas"] == [["Cidade", "RS", 2], ["Cidade", "SC", 1]]
    q = plan(grupos=["ano_entrada", "dias"], medidas=["percentual_aihs"], percentual_por=["ano_entrada"])
    assert [r[:3] for r in db.execute(q).rows] == [(2020, 2, 50), (2020, 3, 50), (2021, 1, 100)]


def test_absence_of_an_event_uses_the_entire_hospital_population():
    query = plan(medidas=["hospitais"], filtros=[filt("hospital_sem_obito_na_base", "true")])
    sql, params = compile_plan(query, 10)
    with duckdb.connect() as conn:
        conn.execute("create table internacao(CNES varchar, MORTE boolean)")
        conn.execute("insert into internacao values ('A',true),('A',false),('B',false),(null,true)")
        assert conn.execute(sql, params).fetchone()[0] == 1


def test_missing_amount_checks_the_raw_value_even_with_null_records():
    with duckdb.connect() as conn:
        conn.execute("create table internacao(VAL_TOT double)")
        conn.execute("insert into internacao values (null), (0), (25)")
        for op, values, expected in [("nulo", [], 1), ("presente", [], 2), ("igual", ["false"], 1)]:
            q = plan(filtros=[Filter(campo="valor_informado", op=op, valores=values)])
            sql, args = compile_plan(q, 10)
            assert conn.execute(sql,args).fetchone()[0] == expected


def test_df_residence_preserves_raw_code_and_groups_district_codes_under_brasilia():
    with duckdb.connect() as conn:
        conn.execute("create table internacao(MUNIC_RES int)")
        conn.execute("insert into internacao values (530010), (530120), (530180), (421100)")
        conn.execute("create table municipios(CO_MUNICIPIO_6D int, SG_UF varchar, NO_MUNICIPIO varchar)")
        conn.execute("insert into municipios values (530010, 'DF', 'Brasília'), (421100, 'SC', 'Outra')")
        q = plan(grupos=["municipio_res", "uf_res"], filtros=[filt("uf_res", "DF")])
        sql, args = compile_plan(q, 20)
        assert conn.execute(sql,args).fetchall() == [("Brasília", "DF", 3, 3)]
        sql, args = compile_plan(q.model_copy(update={"grupos": ["codigo_res"]}), 20)
        assert [r[0] for r in conn.execute(sql,args).fetchall()] == [530010,530120,530180]


@pytest.mark.parametrize(("field", "value", "detail"), [
    ("obito_registrado", "true", "com pelo menos um óbito registrado no recorte"),
    ("hospital_sem_obito_na_base", "false", "com pelo menos um óbito registrado na base"),
    ("hospital_sem_obito_na_base", "true", "sem nenhum óbito registrado na base"),
])
def test_scalar_hospital_count_names_the_event(field, value, detail, db):
    from datasus.database import Result
    from datasus.render import render

    q = plan(medidas=["hospitais"], filtros=[filt(field, value)])
    result = Result("", [], ["hospitais", "_base"], [(2, 7)], False)
    _, answer, _, preview = render(q, result, db.periods, db.diagnoses)
    assert answer == f"Hospitais distintos {detail}: 2."
    assert preview["linhas"] == [[2]]


def test_coordinate_lookup_grounds_longest_names_and_preserves_homonyms(db):
    db.cities = {"alto": {"PR"}, "campo alto": {"MG"}, "bom jardim": {"MA","RJ"}}
    assert db.coordinate_places("Quais as coordenadas de Campo Alto e Bom Jardim?") == {
        "campo alto":["MG"],"bom jardim":["MA","RJ"]}
    assert db.coordinate_places("Quantas internações em Campo Alto?") == {}


def test_registry_codes_and_short_labels_are_matched_before_query(db):
    db.category_labels["tipo_leito"] = {"4": "Leito Adulto", "6": "Leito Pediátrico"}
    assert db.category_label("tipo_leito", "4") == "Leito Adulto"
    assert db.category_label("tipo_leito", "pediatrico") == "Leito Pediátrico"
    assert db.category_label("tipo_leito", "neonatal") == "neonatal"


def test_text_exclusions_are_bound_literals_and_do_not_include_null(db):
    from datasus.catalog import Item
    from datasus.plan import predicate
    condition, args = predicate(filt("cor", "", "preta", op="nao_em"), Item("Cor", "cor"))
    with duckdb.connect() as c:
        rows = c.execute("select cor from (values (NULL), (''), ('Preta'), ('Branca')) t(cor) where " + condition, args).fetchall()
    assert rows == [('Branca',)]


def test_discharge_count_uses_recorded_exit_date(db):
    q = plan(medidas=["altas"], filtros=[filt("ano_saida", "2020")])
    assert db.execute(q).rows[0][0] == 2
