"""Compose catalog aggregates. Identifiers come only from validated plan fields."""
from dataclasses import replace

from .catalog import FIELDS, METRICS, MUNICIPAL_INDICATORS
from .plan import Filter, InvalidPlan, compile_plan, predicate


def columns(plan):
    a = plan.analise
    metric = plan.medidas[0]
    label = METRICS[plan.fonte][metric].label
    groups = {k: FIELDS[plan.fonte][k].label for k in plan.grupos}
    if a.operacao == "contar_grupos":
        return {"quantidade": "Quantidade de grupos (" + ", ".join(groups.values()) + ")"}
    if a.operacao == "razao_percentual":
        denominator = METRICS[plan.fonte][plan.medidas[1]].label
        return {**groups, "resultado": f"{label} / {denominator} (%)"}
    if a.operacao == "diferenca_grupos":
        c = a.contraste
        unit = " (p.p.)" if "%" in label else ""
        dimension = FIELDS[plan.fonte][c.campo].label
        return {**groups, "resultado": f"Diferença de {label} por {dimension} ({c.primeiro} menos {c.segundo}){unit}"}
    if a.operacao == "taxa_municipal_quantis":
        return {"quantil": "Quantil de " + MUNICIPAL_INDICATORS[a.municipal.indicador][0],
                "municipios": "Municípios", metric: label, "populacao": "Habitantes",
                "taxa": f"{label} por {a.municipal.escala} habitantes"}
    if a.operacao == "quantis":
        return {"quantil": "Quantil", "grupos": "Número de grupos", "minimo": "Mínimo", "maximo": "Máximo", "media": "Média"}
    if a.operacao == "diferenca_periodos":
        lo, hi, start, end = a.periodos
        return {**groups, "inicial": f"{label} ({lo}–{hi})", "final": f"{label} ({start}–{end})",
                "diferenca": "Queda absoluta" if a.sentido == "menor" else "Crescimento absoluto"}
    base = {**groups, **{k: METRICS[plan.fonte][k].label for k in plan.medidas}}
    if a.operacao in {"acumulado_ate", "acumulado_atingir"}:
        return {**base, "percentual_acumulado": "Participação acumulada (%)"}
    if a.operacao == "comparar_referencia":
        return {**base, "referencia": "Referência do conjunto"}
    if a.operacao == "media_movel":
        return {**base, "media_movel": f"Média móvel ({a.tamanho} anos)"}
    return base


def municipal_rates(plan, local, params, cap):
    """Preaggregate events at the municipality grain before joining annual stocks."""
    a = plan.analise
    cohort = a.municipal
    if (not cohort or cohort.indicador not in MUNICIPAL_INDICATORS or not 1 <= cohort.ano <= 9999
            or not 1 <= cohort.escala <= 1_000_000 or not 2 <= a.tamanho <= 100):
        raise InvalidPlan("Informe indicador municipal, ano, escala da taxa e número de quantis.")
    if (plan.fonte != "internacoes" or plan.grupos != ["codigo_res"] or
            len(plan.medidas) != 1 or plan.medidas[0] not in {"aihs", "obitos", "uso_uti"} or
            a.referencia_por or plan.minimo_aihs or plan.top or plan.incluir_empates):
        raise InvalidPlan("Taxas populacionais requerem contagem por município de residência sem ranking ou mínimo.")
    if not any(f.campo in {"ano_entrada", "ano_saida"} and f.op == "igual" for f in plan.filtros):
        raise InvalidPlan("Informe o ano das internações no campo de entrada ou saída.")
    indicator = MUNICIPAL_INDICATORS[cohort.indicador][1]
    metric = plan.medidas[0]
    criteria = ["s.NU_ANO = ?", f"s.{indicator} IS NOT NULL", "s.QT_POPULACAO > 0"]
    cohort_params = [cohort.ano]
    geo = {"codigo_res":"codigo_municipio", "municipio_res":"municipio", "uf_res":"uf"}
    for f in plan.filtros:
        if f.campo in geo:
            if f.op not in {"igual", "em"}:
                raise InvalidPlan("O recorte municipal compartilhado requer uma seleção explícita de lugares.")
            condition, values = predicate(f, FIELDS["indicadores"][geo[f.campo]])
            criteria.append(condition)
            cohort_params.extend(values)
    geo_join = ("LEFT JOIN municipios ms ON ms.CO_MUNICIPIO_6D = s.CO_MUNICIPIO_6D"
                if any(f.campo in {"municipio_res", "uf_res"} for f in plan.filtros) else "")
    numerator = (f"CASE WHEN count(*) FILTER (WHERE e.codigo_res IS NOT NULL AND e.{metric} IS NULL) > 0 "
                 f"THEN NULL ELSE sum(coalesce(e.{metric}, 0)) END")
    query = f"""WITH eventos AS ({local}), municipios_ano AS (
        SELECT s.CO_MUNICIPIO_6D AS codigo, min(s.{indicator}) AS indicador,
               CASE WHEN count(*) = 1 THEN min(s.QT_POPULACAO)
                    ELSE error('Mais de um indicador por município e ano') END AS habitantes
        FROM socioeconomico s {geo_join} WHERE {' AND '.join(criteria)}
        GROUP BY s.CO_MUNICIPIO_6D
    ), estratos AS (
        SELECT codigo, habitantes, ntile({a.tamanho}) OVER (ORDER BY indicador, codigo) AS quantil
        FROM municipios_ano
    )
    SELECT quantil, count(*) AS municipios, {numerator} AS {metric},
           sum(habitantes) AS populacao, ? * ({numerator})::DOUBLE / sum(habitantes) AS taxa
    FROM estratos LEFT JOIN eventos e ON codigo = e.codigo_res
    GROUP BY quantil ORDER BY quantil"""
    if cap is not None:
        query += f" LIMIT {cap+1}"
    return query, [*params, *cohort_params, cohort.escala]


def aggregate_arithmetic(plan, cap, supplementary):
    """Compute a ratio on a common population, or subtract two explicitly scoped aggregates."""
    a = plan.analise
    if (plan.top or plan.ordenar or plan.percentual_por or plan.top_por or plan.incluir_empates
            or plan.minimo_aihs or a.referencia_por):
        raise InvalidPlan("Aritmética de medidas aceita recortes e grupos, sem ranking ou limiar de volume.")
    base = plan.model_copy(update={"analise": None})
    groups = ", ".join(plan.grupos)
    if a.operacao == "razao_percentual":
        if len(plan.medidas) != 2 or a.contraste:
            raise InvalidPlan("Informe exatamente duas medidas na ordem numerador, denominador.")
        inner, args = compile_plan(base, None, supplementary, aggregate_only=True)
        num, den = plan.medidas
        expression = f"100.0 * {num} / nullif({den}, 0)"
    else:
        c = a.contraste
        if (len(plan.medidas) != 1 or not c or c.campo not in FIELDS[plan.fonte]
                or c.campo in plan.grupos or any(f.campo == c.campo for f in plan.filtros)):
            raise InvalidPlan("Informe uma medida, um campo de contraste e dois valores diferentes dos grupos e filtros comuns.")
        item = FIELDS[plan.fonte][c.campo]
        column = replace(item, sql=c.campo, month_date="")
        conditions = [predicate(Filter(campo=c.campo, op="igual", valores=[v]), column) for v in (c.primeiro, c.segundo)]
        if conditions[0] == conditions[1]:
            raise InvalidPlan("Os dois grupos de comparação devem ser distintos.")
        scope = Filter(campo=c.campo, op="em", valores=[c.primeiro, c.segundo])
        parts = base.model_copy(update={"grupos": [*plan.grupos, c.campo], "filtros": [*plan.filtros, scope]})
        inner, args = compile_plan(parts, None, supplementary, aggregate_only=True)
        terms = [f"max({plan.medidas[0]}) FILTER (WHERE {cond})" for cond, _ in conditions]
        expression = " - ".join(terms)
        args.extend(value for _, values in conditions for value in values)
    query = f"WITH medidas AS ({inner}) SELECT {groups + ', ' if groups else ''}{expression} AS resultado FROM medidas"
    if groups:
        if a.operacao == "diferenca_grupos":
            query += f" GROUP BY {groups}"
        query += f" ORDER BY {groups}"
    if cap is not None:
        query += f" LIMIT {cap+1}"
    return query, args


def compile_analysis(plan, cap, supplementary):
    a = plan.analise
    if a.operacao in {"razao_percentual", "diferenca_grupos"}:
        return aggregate_arithmetic(plan, cap, supplementary)
    if not plan.medidas or not plan.grupos or plan.percentual_por:
        raise InvalidPlan("Informe medidas e grupos da agregação de origem da análise.")
    if (not 0 <= plan.top <= 500 or len(set(a.referencia_por)) != len(a.referencia_por)
            or not set(a.referencia_por) <= set(plan.grupos)):
        raise InvalidPlan("Quantidade de grupos ou partições da análise inválidas.")
    if plan.top_por and (a.operacao != "comparar_referencia" or not plan.top
                         or plan.ordenar not in plan.medidas or not set(plan.top_por) < set(plan.grupos)):
        raise InvalidPlan("A comparação com ranking local exige partições, medida de ordenação e top.")
    base = plan.model_copy(update=dict(analise=None, ordenar="", top=0, top_por=[], incluir_empates=False))
    def aggregate(**updates):
        return compile_plan(base.model_copy(update=updates), None, supplementary, aggregate_only=True)
    local, args = aggregate()
    if a.operacao == "contar_grupos":
        if (len(plan.medidas) != 1 or a.tamanho < 0 or plan.top or plan.minimo_aihs or plan.ordenar
                or plan.incluir_empates or a.referencia_por):
            raise InvalidPlan("Informe grupos, uma medida e o limiar inclusivo da contagem.")
        op = ">=" if a.sentido == "maior" else "<="
        return f"WITH grupos AS ({local}) SELECT count(*) AS quantidade FROM grupos WHERE {plan.medidas[0]} {op} ?", [*args, a.tamanho]
    if a.operacao == "taxa_municipal_quantis":
        return municipal_rates(plan, local, args, cap)
    metric = plan.medidas[0]
    group_keys = ", ".join(plan.grupos)
    part = "PARTITION BY " + ", ".join(a.referencia_por) + " " if a.referencia_por else ""
    direction = "DESC" if a.sentido == "maior" else "ASC"
    ctes = ["grupos AS (" + local + ")"]
    order = group_keys
    if a.operacao == "comparar_referencia":
        if set(a.referencia_por) == set(plan.grupos):
            raise InvalidPlan("A referência deve reunir mais grupos do que a unidade comparada.")
        other, shared_args = aggregate(grupos=a.referencia_por, medidas=[metric], minimo_aihs=0)
        ctes.append("populacao AS (" + other + ")")
        args += shared_args
        join = ("JOIN populacao USING (" + ", ".join(a.referencia_por) + ")") if a.referencia_por else "CROSS JOIN populacao"
        op = ">" if a.sentido == "maior" else "<"
        query = f"SELECT grupos.*, populacao.{metric} AS referencia FROM grupos {join} WHERE grupos.{metric} {op} populacao.{metric}"
        order = f"grupos.{metric} {direction}, {group_keys}"
    elif a.operacao == "diferenca_periodos":
        if len(a.periodos) != 4 or a.campo_tempo not in FIELDS[plan.fonte]:
            raise InvalidPlan("Especifique o campo anual e os quatro limites inclusivos dos períodos.")
        if len(plan.medidas) != 1 or metric not in {"aihs", "obitos", "uso_uti", "vinculos", "registros"}:
            raise InvalidPlan("A diferença de contagens requer uma medida aditiva.")
        ctes, args = [], []
        for idx, name in enumerate(("primeiro", "segundo")):
            lo, hi = a.periodos[2*idx:2*idx+2]
            if not 1 <= lo <= hi <= 9999:
                raise InvalidPlan("Período anual inválido.")
            extra = [Filter(campo=a.campo_tempo, op=op, valores=[str(v)]) for op,v in (("min",lo),("max",hi))]
            inner, params = aggregate(filtros=plan.filtros+extra, minimo_aihs=base.minimo_aihs if idx==0 else 0)
            ctes.append(f"{name} AS ({inner})")
            args += params
        join = "LEFT JOIN" if base.minimo_aihs else "FULL JOIN"
        keys = ", ".join(f"coalesce(p.{k},s.{k}) AS {k}" for k in plan.grupos)
        on = " AND ".join(f"p.{k} IS NOT DISTINCT FROM s.{k}" for k in plan.grupos)
        diff = "inicial - final" if a.sentido == "menor" else "final - inicial"
        query = (f"SELECT {keys}, coalesce(p.{metric},0) AS inicial, coalesce(s.{metric},0) AS final, "
                 f"{diff} AS diferenca FROM primeiro p {join} segundo s ON {on}")
        order = "diferenca DESC, " + group_keys
    elif a.operacao == "intersecao_rankings":
        if len(plan.medidas) < 2 or not 1 <= a.tamanho <= 500:
            raise InvalidPlan("A interseção exige pelo menos duas medidas e a profundidade dos rankings.")
        func = "rank" if plan.incluir_empates else "row_number"
        tie = "" if plan.incluir_empates else ", " + group_keys
        ranks = [f"{func}() OVER ({part}ORDER BY {m} {direction} NULLS LAST{tie}) <= {a.tamanho}" for m in plan.medidas]
        query = "SELECT * FROM grupos QUALIFY " + " AND ".join(ranks)
    elif a.operacao in {"acumulado_ate", "acumulado_atingir"}:
        if (a.limiar_percentual is None or not 0 < a.limiar_percentual <= 100 or len(plan.medidas) != 1
                or metric not in {"vinculos", "aihs", "registros", "obitos", "uso_uti", "cadastrados"}
                or plan.top or plan.minimo_aihs or plan.incluir_empates or set(plan.grupos) == set(a.referencia_por)):
            raise InvalidPlan("Acumulado requer uma contagem aditiva, grupos e corte percentual entre 0 e 100.")
        # Codes distinguish homonyms and provide stable tie breaks before display names.
        identities = sorted(plan.grupos, key=lambda k: not (k.startswith("codigo") or k == "cnes"))
        sort = f"{metric} {direction} NULLS LAST, " + ", ".join(identities)
        ctes.append(f"acum AS (SELECT *, sum({metric}) OVER ({part}ORDER BY {sort} ROWS UNBOUNDED PRECEDING) AS soma, "
                    f"sum({metric}) OVER ({part}) AS total FROM grupos)")
        test = "soma * 100 <= ? * total" if a.operacao == "acumulado_ate" else f"(soma - {metric}) * 100 < ? * total"
        query = f"SELECT *, 100.0 * soma / nullif(total, 0) AS percentual_acumulado FROM acum WHERE total > 0 AND {test}"
        args.append(a.limiar_percentual)
        order = ", ".join([*a.referencia_por, sort])
    elif a.operacao == "quantis":
        if not 2 <= a.tamanho <= 100 or a.referencia_por:
            raise InvalidPlan("Use entre 2 e 100 quantis sobre o conjunto de grupos.")
        ctes.append(f"distribuicao AS (SELECT {metric}, ntile({a.tamanho}) OVER (ORDER BY {metric}, {group_keys}) AS quantil FROM grupos WHERE {metric} IS NOT NULL)")
        query = (f"SELECT quantil, count(*) AS grupos, min({metric}) AS minimo, max({metric}) AS maximo, "
                 f"avg({metric}) AS media FROM distribuicao GROUP BY quantil")
        order = "quantil"
    elif a.operacao == "media_movel":
        if (not 1 <= a.tamanho <= 100 or a.campo_tempo not in plan.grupos
                or set(plan.grupos) != {a.campo_tempo, *a.referencia_por} or a.campo_tempo in a.referencia_por):
            raise InvalidPlan("A média móvel requer grupo anual, tamanho da janela e partições restantes.")
        query = (f"SELECT *, avg({metric}) OVER ({part}ORDER BY {a.campo_tempo} "
                 f"RANGE BETWEEN {a.tamanho-1} PRECEDING AND CURRENT ROW) AS media_movel FROM grupos")
    if plan.top_por:
        ctes.append("elegiveis AS (" + query + ")")
        rank_metric = f"{plan.ordenar} {'DESC' if plan.decrescente else 'ASC'} NULLS LAST"
        rank_order = rank_metric if plan.incluir_empates else f"{rank_metric}, {group_keys}"
        rank_fn = "rank" if plan.incluir_empates else "row_number"
        keys = ", ".join(plan.top_por)
        query = (f"SELECT * FROM elegiveis QUALIFY {rank_fn}() OVER "
                 f"(PARTITION BY {keys} ORDER BY {rank_order}) <= ?")
        args.append(plan.top)
        order = f"{keys}, {rank_metric}, {group_keys}"
    limits = [n for n in (None if plan.top_por else plan.top, cap+1 if cap is not None else None) if n]
    limit = f" LIMIT {min(limits)}" if limits else ""
    return "WITH " + ",\n".join(ctes) + "\n" + query + " ORDER BY " + order + limit, args
