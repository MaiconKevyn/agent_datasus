import duckdb
import pytest

from datasus.clarification import reconcile_group_request
from datasus.plan import Analysis, Filter, InvalidPlan, Plan, compile_plan


def query(**changes):
    fields = dict(acao="consultar", mensagem="", fonte="internacoes", medidas=["aihs"],
                  grupos=["cnes"], filtros=[], ordenar="", decrescente=True, top=0)
    return Plan(**(fields | changes))


def analysis(op, **changes):
    fields = dict(operacao=op, campo_tempo="", periodos=[], tamanho=0, referencia_por=[], sentido="maior")
    return Analysis(**(fields | changes))


@pytest.fixture
def conn():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE internacao (N_AIH INTEGER, CNES VARCHAR, MORTE BOOLEAN, DT_INTER DATE)")
        db.execute("INSERT INTO internacao VALUES (1,'A',true,'2018-05-01'),(2,'A',false,'2018-07-17'),"
                   "(3,'B',false,'2019-01-01'),(4,'B',false,'2021-01-01'),(5,'C',false,'2021-11-01')")
        yield db


def run(conn, plan, **kwargs):
    sql, args = compile_plan(plan, 500, **kwargs)
    rows = conn.execute(sql, args)
    return [dict(zip([c[0] for c in rows.description], row)) for row in rows.fetchall()]


def test_reference_is_weighted_before_volume_cut(conn):
    p = query(medidas=["mortalidade", "aihs"], minimo_aihs=2, analise=analysis("comparar_referencia"))
    r, = run(conn, p)
    assert (r["cnes"], r["mortalidade"], r["referencia"]) == ("A", 50, 20)


def test_period_difference_keeps_missing_second_period(conn):
    p = query(minimo_aihs=2, analise=analysis("diferenca_periodos", campo_tempo="ano_entrada",
              periodos=[2018, 2019, 2020, 2021], sentido="menor"))
    assert run(conn, p) == [dict(cnes="A", inicial=2, final=0, diferenca=2)]


def test_moving_window_is_calendar_based(conn):
    p = query(grupos=["ano_entrada"], analise=analysis("media_movel", campo_tempo="ano_entrada", tamanho=2))
    assert [r["media_movel"] for r in run(conn, p)] == [2, 1.5, 2]


def test_quantiles_and_intersection(conn):
    p = query(analise=analysis("quantis", tamanho=2))
    assert [(r["grupos"], r["minimo"], r["maximo"]) for r in run(conn, p)] == [(2, 1, 2), (1, 2, 2)]
    p = query(medidas=["aihs", "mortalidade"], analise=analysis("intersecao_rankings", tamanho=1))
    assert [r["cnes"] for r in run(conn, p)] == ["A"]


def test_partitioned_distinct_matches_direct_with_nulls_duplicates_and_filters(conn):
    conn.execute("CREATE TABLE internacao_procedimento (N_AIH INT, PROC_REA VARCHAR)")
    conn.execute("INSERT INTO internacao_procedimento VALUES (1,'A'),(1,'A'),(1,'B'),(2,'B'),(3,'B'),(NULL,'B')")
    p = query(fonte="procedimentos", medidas=["aihs_distintas"], grupos=["codigo_proc"])
    for filters in ([], [Filter(campo="codigo_proc", op="igual", valores=["B"])]):
        q = p.model_copy(update={"filtros": filters})
        assert run(conn,q) == run(conn,q,partitions=[1,2,2,3])
    assert [r["aihs_distintas"] for r in run(conn, p, partitions=[1,2,3])] == [1,3]


def test_extrema_and_explicit_tiebreak():
    p = query(top_por=["sexo"], top=1, ordenar="aihs", grupos=["sexo","cnes"])
    assert reconcile_group_request(p, "Qual hospital teve o maior volume por sexo?").incluir_empates
    assert not reconcile_group_request(p, "Desempate por CNES.").incluir_empates


def test_invalid_analytic_identifiers_and_limits(conn):
    with pytest.raises(InvalidPlan):
        run(conn, query(analise=analysis("comparar_referencia", referencia_por=["ausente"])))
    with pytest.raises(InvalidPlan):
        run(conn, query(analise=analysis("media_movel", campo_tempo="ano_entrada", tamanho=-1)))


def test_scope_review_uses_catalog_evidence_only():
    from datasus.planner import matching_measures
    assert matching_measures("Quais foram as taxas de mortalidade infantil?")[0]["fonte"] == "indicadores"
    assert not matching_measures("Qual era a prescrição de aspirina?")


def test_list_diagnoses_excludes_missing_markers_without_dropping_zero_measure_values():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE internacao(DIAG_PRINC VARCHAR)")
        db.execute("INSERT INTO internacao VALUES (NULL),(''),('0000'),('0'),('A09'),('A09')")
        p = query(grupos=["cid_principal"], medidas=[])
        assert [r["cid_principal"] for r in run(db,p)] == ["A09"]


def test_scalar_registry_count_preserves_explicit_breakdowns():
    p = query(fonte="cad_municipio", medidas=["cadastrados"], grupos=["municipio", "uf"])
    assert not reconcile_group_request(p, "Quantos municípios estão no Acre?").grupos
    assert reconcile_group_request(p, "Quantos municípios por UF?").grupos == p.grupos


def test_table_grounding_comes_from_source_catalog():
    from datasus.database import normalized
    from datasus.planner import named_sources
    matched, = named_sources(normalized("Qual o valor observado na tabela socioeconômica?"))
    assert (matched["tabela"],matched["fonte"]) == ("socioeconomico","indicadores")
    assert "maior_pib_per_capita" in matched["medidas"] and "ano" in matched["dimensoes"]
    assert named_sources("use a tabela de municipios")[0]["fonte"]=="cad_municipio"
    assert named_sources("use a tabela socioeconomica_externa")==[]


def test_per_year_rank_preserves_eligibility_and_does_not_compare_to_a_population(conn):
    p = query(grupos=["ano_entrada","cnes"], top=1, ordenar="aihs", minimo_aihs=1)
    prompt = "Qual estabelecimento teve maior volume em cada ano de entrada?"
    local = reconcile_group_request(p, prompt)
    assert local.top_por == ["ano_entrada"] and local.minimo_aihs == 1
    assert {r["ano_entrada"] for r in run(conn,local)} == {2018,2019,2021}
    invented = p.model_copy(update={"analise": analysis("comparar_referencia", referencia_por=["ano_entrada"])})
    with pytest.raises(InvalidPlan, match="top_por"):
        reconcile_group_request(invented, prompt)
    assert not reconcile_group_request(p, "Escolha um único líder no conjunto dos anos.").top_por


def test_rank_with_requested_population_comparison_is_limited_per_partition(conn):
    conn.execute("INSERT INTO internacao VALUES (6,'C',false,'2018-02-01'),(7,'A',true,'2021-02-01')")
    p = query(grupos=["ano_entrada","cnes"], medidas=["mortalidade"], top=1, ordenar="mortalidade",
              analise=analysis("comparar_referencia", referencia_por=["ano_entrada"]))
    reconciled = reconcile_group_request(p, "Em cada ano, qual hospital liderou entre os acima da média anual?")
    assert {(r["ano_entrada"],r["cnes"]) for r in run(conn,reconciled)} == {(2018,"A"),(2021,"A")}


def test_category_qualifier_applies_to_the_named_cid_filter():
    from datasus.clarification import reconcile_cid_categories
    f = Filter(campo="cid_principal", op="igual", valores=["J18"])
    p = query(filtros=[f])
    assert reconcile_cid_categories(p, "Internações da categoria CID-10 J18").filtros[0].campo == "categoria_cid"
    for q in ("Código exato J18", "Categoria J18.9", "Categoria J11 e código exato J18"):
        assert reconcile_cid_categories(p,q).filtros == [f]


def test_single_key_registry_attribute_accepts_redundant_group_but_not_a_list_of_keys():
    f = Filter(campo="codigo", op="em", valores=["X"])
    p = query(fonte="cad_nacionalidade", grupos=["codigo"], medidas=["descricao_cadastral"], filtros=[f])
    fixed = reconcile_group_request(p, "Descrição do código X?")
    assert fixed.grupos == [] and fixed.filtros[0].op == "igual"
    compile_plan(fixed,50)
    several = p.model_copy(update={"filtros":[f.model_copy(update={"valores":["X","Y"]})]})
    assert reconcile_group_request(several, "Quais as duas descrições?").grupos == ["codigo"]


def test_amount_filters_and_charged_means_keep_zeros_distinct_from_missing(conn):
    conn.execute("ALTER TABLE internacao ADD COLUMN VAL_SP DOUBLE")
    conn.execute("UPDATE internacao SET VAL_SP = CASE N_AIH WHEN 1 THEN -2.5 WHEN 2 THEN 0 "
                 "WHEN 3 THEN 10.25 WHEN 4 THEN 20.25 END")
    p = query(grupos=[], medidas=["profissional_medio", "profissional_medio_positivo"])
    row, = run(conn, p)
    assert row["profissional_medio"] == 7
    assert row["profissional_medio_positivo"] == 15.25
    for op, value, expected in [("maior", "10,25", 1), ("min", "10.25", 2),
                                ("menor", "0", 1), ("presente", None, 4)]:
        f = Filter(campo="valor_servico_profissional", op=op, valores=[value] if value else [])
        result, = run(conn, query(grupos=[], filtros=[f]))
        assert result["aihs"] == expected
    with pytest.raises(InvalidPlan):
        run(conn, query(filtros=[Filter(campo="valor_servico_profissional", op="maior", valores=["NaN"])]))


def test_recurring_quarter_keeps_admission_or_discharge_year_filter(conn):
    conn.execute("ALTER TABLE internacao ADD COLUMN DT_SAIDA DATE")
    conn.execute("UPDATE internacao SET DT_SAIDA=DATE '2020-12-15' WHERE N_AIH<3")
    p = query(grupos=[], filtros=[Filter(campo="trimestre_civil_saida", op="igual", valores=["4"]),
                                  Filter(campo="ano_saida", op="igual", valores=["2020"])])
    assert run(conn,p)[0]["aihs"] == 2
    quarter = Filter(campo="trimestre_civil_entrada", op="igual", valores=["3"])
    assert run(conn,query(grupos=[], filtros=[quarter]))[0]["aihs"] == 1
    with pytest.raises(InvalidPlan):
        run(conn,query(grupos=[], filtros=[quarter.model_copy(update={"valores":["0"]})]))


def test_named_disease_breakdown_keeps_children_and_respects_explicit_codes():
    from datasus.clarification import reconcile_cid_categories
    f = Filter(campo="cid_principal", op="igual", valores=["J45"])
    p = query(grupos=["cid_principal"], filtros=[f])
    term = "asma"
    assert reconcile_cid_categories(p, "Detalhe a asma por CID.", {term:["J45"]}).filtros[0].campo == "categoria_cid"
    for wording, matches in [("Código literal J45 para asma", {term:["J45"]}),
                             ("Asma nos registros com J45", {term:["J45"]}),
                             ("Detalhe por CID", {term:["J45","J46"]})]:
        assert reconcile_cid_categories(p, wording, matches).filtros == [f]


def test_service_type_dimension_and_registry_use_the_dictionary(conn):
    conn.execute("CREATE TABLE marca_uti(MARCA_UTI INTEGER, DESCRICAO VARCHAR)")
    conn.execute("INSERT INTO marca_uti VALUES (0,'Sem uso'),(42,'Modalidade cadastrada')")
    conn.execute("ALTER TABLE internacao ADD COLUMN MARCA_UTI INTEGER DEFAULT 0")
    conn.execute("UPDATE internacao SET MARCA_UTI=42 WHERE N_AIH=1")
    p = query(grupos=["tipo_uti"], filtros=[Filter(campo="uti", op="igual", valores=["true"])])
    row, = run(conn,p)
    assert (row["tipo_uti"],row["aihs"]) == ("Modalidade cadastrada",1)
    lookup = query(fonte="cad_tipo_uti", grupos=[], medidas=["descricao_cadastral"],
                   filtros=[Filter(campo="codigo",op="igual",valores=["42"])])
    assert run(conn,lookup)[0]["descricao_cadastral"] == "Modalidade cadastrada"


def test_monetary_context_keeps_independent_components():
    from datasus.planner import monetary_context
    matches = monetary_context("val_sh informado e gastos de terapia intensiva acima de dez reais")
    assert {m["campo"] for m in matches} == {"valor_servico_hospitalar","valor_uti"}
    assert monetary_context("dias de permanencia na uti") == []


def test_unspecified_treatment_of_recorded_billing_amount_exposes_both_denominators():
    from datasus.clarification import clarify_recorded_amount
    condition = Filter(campo="valor_servico_profissional",op="presente",valores=[])
    p = query(medidas=["profissional_medio"],filtros=[condition])
    assert clarify_recorded_amount(p,"Média por hospital onde há valor profissional informado").medidas == [
        "profissional_medio_positivo", "profissional_medio"]
    for q in ("Média de valores não nulos", "Valor informado, incluindo zeros"):
        assert clarify_recorded_amount(p,q) == p
    other = p.model_copy(update={"filtros":[condition.model_copy(update={"campo":"valor_aih"})]})
    assert clarify_recorded_amount(other,"Somente quando há valor total registrado") == other


def test_place_perspective_must_be_attached_to_the_mentioned_location():
    from datasus.clarification import CHOICES, PlaceChoice
    loc = PlaceChoice("no estado da Bahia","")
    assert loc.stated_perspective("Pacientes residentes no estado da Bahia") == CHOICES[0]
    assert loc.stated_perspective("Atendimentos em hospitais da Bahia") == CHOICES[1]
    assert loc.stated_perspective("Pacientes no estado da Bahia") is None
    assert loc.stated_perspective("Residentes em Sergipe atendidos em Salvador, Bahia") is None
    assert loc.stated_perspective("Residentes ou hospitais da Bahia") is None


def test_cumulative_boundary_and_crossing_row(conn):
    p = query(analise=analysis("acumulado_ate", limiar_percentual=60))
    assert [(r["cnes"],r["percentual_acumulado"]) for r in run(conn,p)] == [("A",40)]
    p.analise.operacao = "acumulado_atingir"
    assert [r["cnes"] for r in run(conn,p)] == ["A","B"]
    p.analise.limiar_percentual = 80
    assert [r["cnes"] for r in run(conn,p)] == ["A","B"]


def test_percentile_applies_to_filtered_population_before_grouping(conn):
    conn.execute("alter table internacao add column DIAS_PERM integer")
    conn.execute("update internacao set DIAS_PERM=case N_AIH when 1 then 100 when 2 then 100 when 3 then 1 when 4 then 10 end")
    cut = Filter(campo="dias",op="acima_percentil",valores=["50"])
    period = Filter(campo="ano_entrada",op="min",valores=["2019"])
    rows = run(conn,query(grupos=["cnes"], filtros=[cut,period]))
    assert [(r["cnes"],r["aihs"]) for r in rows] == [("B",1)]
    cut.valores = ["110"]
    with pytest.raises(InvalidPlan):
        run(conn,query(filtros=[cut]))


def test_field_comparison_uses_both_columns_and_rejects_incompatible_domains(conn):
    conn.execute("alter table internacao add column VAL_SH DOUBLE")
    conn.execute("alter table internacao add column VAL_SP DOUBLE")
    conn.execute("update internacao set VAL_SH=23, VAL_SP=case when N_AIH<3 then 12 else 23 end")
    comp = Filter(campo="valor_servico_hospitalar",op="diferente_campo",valores=["valor_servico_profissional"])
    assert run(conn, query(grupos=[],filtros=[comp]))[0]["aihs"] == 2
    comp.valores = ["codigo_proc"]
    with pytest.raises(InvalidPlan):
        run(conn,query(filtros=[comp]))


def test_municipal_quantiles_keep_zero_events_and_sum_denominators(conn):
    conn.execute("alter table internacao add column MUNIC_RES integer default 1")
    conn.execute("create table socioeconomico(CO_MUNICIPIO_6D integer, NU_ANO integer, QT_POPULACAO integer, QT_LEITOS_SUS integer)")
    conn.execute("insert into socioeconomico values(1,2018,100,1),(2,2018,300,1),(3,2018,100,3),"
                 "(4,2018,0,4),(5,2018,100,NULL),(1,2017,90,0)")
    p = query(grupos=["codigo_res"], filtros=[Filter(campo="ano_entrada",op="igual",valores=["2018"])],
              analise=analysis("taxa_municipal_quantis", tamanho=2,municipal=dict(indicador="leitos",ano=2018,escala=100)))
    rows = run(conn,p)
    assert [(r["municipios"],r["aihs"],r["populacao"],r["taxa"]) for r in rows] == [(2,2,400,.5),(1,0,100,0)]


def test_explicit_event_year_precedes_default_outcome_date():
    p = query(grupos=["ano_saida","sexo"], medidas=["obitos"], ordenar="ano_saida")
    fixed = reconcile_group_request(p,"Mostre óbitos por sexo e por ano de admissão.")
    assert fixed.grupos == ["ano_entrada","sexo"] and fixed.ordenar == "ano_entrada"
    assert reconcile_group_request(p,"Compare ano de saída e ano de entrada.").grupos == p.grupos
    cumulative = query(grupos=["ano_entrada"], analise=analysis("acumulado_ate", limiar_percentual=50))
    assert reconcile_group_request(cumulative, "Ordene os anos de alta pelo volume acumulado.").grupos == ["ano_saida"]


def test_arithmetic_compares_two_populations_and_preserves_missing_group(conn):
    p = query(medidas=["aihs"], grupos=["ano_entrada"], analise=analysis(
        "diferenca_grupos", contraste=dict(campo="cnes", primeiro="A", segundo="C")))
    assert run(conn, p) == [dict(ano_entrada=2018, resultado=None), dict(ano_entrada=2021, resultado=None)]
    p = p.model_copy(update={"grupos": []})
    assert run(conn, p) == [dict(resultado=1)]


def test_ratio_is_ratio_of_aggregates_and_order_is_explicit(conn):
    p = query(grupos=[], medidas=["obitos", "aihs"], analise=analysis("razao_percentual"))
    assert run(conn,p) == [dict(resultado=20.0)]
    ranked = query(grupos=["cnes"], ordenar="aihs", top=1, desempates=["-cnes"])
    assert run(conn,ranked)[0]["cnes"] == "B"
    with pytest.raises(InvalidPlan):
        run(conn,ranked.model_copy(update={"desempates":["-idade"]}))


def test_count_entities_after_aggregation(conn):
    p = query(grupos=["cnes"], analise=analysis("contar_grupos",tamanho=2,sentido="maior"))
    assert run(conn,p) == [dict(quantidade=2)]
