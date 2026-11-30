import math
import re
from calendar import monthrange
from dataclasses import replace
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .catalog import BASE, COMPARABLE_FIELDS, FIELDS, JOINS, LOOKUP_KEYS, METRICS, MUNICIPAL_INDICATORS, SOC, SUPPLEMENTARY_JOINS


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Filter(StrictModel):
    campo: str
    op: Literal["igual", "em", "diferente", "nao_em", "min", "max", "maior", "menor", "prefixo", "nulo", "presente", "fora_intervalo", "igual_campo", "diferente_campo", "acima_percentil", "abaixo_percentil"]
    valores: list[str]


class MunicipalRates(StrictModel):
    indicador: str
    ano: int
    escala: int


class Contrast(StrictModel):
    campo: str
    primeiro: str
    segundo: str


class Analysis(StrictModel):
    operacao: Literal["diferenca_periodos", "media_movel", "quantis", "comparar_referencia", "intersecao_rankings", "acumulado_ate", "acumulado_atingir", "taxa_municipal_quantis", "razao_percentual", "diferenca_grupos", "contar_grupos"]
    campo_tempo: Literal["", "ano_entrada", "ano_saida", "ano"]
    periodos: list[int]
    tamanho: int
    referencia_por: list[str]
    sentido: Literal["maior", "menor"]
    limiar_percentual: float | None = None
    municipal: MunicipalRates | None = None
    contraste: Contrast | None = None


class Plan(StrictModel):
    acao: Literal["consultar", "esclarecer", "esclarecer_local", "fora", "insuficiente"]
    mensagem: str
    fonte: str
    medidas: list[str]
    grupos: list[str]
    filtros: list[Filter]
    ordenar: str
    desempates: list[str] = Field(default_factory=list)
    decrescente: bool
    top: int
    mudanca_de_local: str = ""
    cortes_idade: list[int] = Field(default_factory=list)
    minimo_aihs: int = 0
    top_por: list[str] = Field(default_factory=list)
    percentual_por: list[str] = Field(default_factory=list)
    incluir_empates: bool = False
    analise: Analysis | None = None


def planner_schema(analytical=False):
    """Constrain identifier tokens during generation; compile_plan enforces source compatibility."""
    schema = Plan.model_json_schema()
    props = schema["properties"]
    if not analytical:
        props.pop("analise")
        schema["$defs"].pop("Analysis")
        schema["$defs"].pop("MunicipalRates")
        schema["$defs"].pop("Contrast")
    else:
        details = schema["$defs"]["Analysis"]
        details["required"] = list(details["properties"])
        for prop in details["properties"].values():
            prop.pop("default", None)
        schema["$defs"]["MunicipalRates"]["properties"]["indicador"]["enum"] = sorted(MUNICIPAL_INDICATORS)
    # Required in OpenAI strict mode; old saved plans still parse with the empty default.
    for prop in props.values():
        prop.pop("default", None)
    schema["required"] = list(props)
    measures = sorted(set().union(*METRICS.values()))
    dimensions = sorted(set().union(*FIELDS.values()))
    props["fonte"]["enum"] = ["", *BASE]
    props["medidas"]["items"]["enum"] = measures
    props["grupos"]["items"]["enum"] = dimensions
    props["top_por"]["items"]["enum"] = dimensions
    props["percentual_por"]["items"]["enum"] = dimensions
    schema["$defs"]["Filter"]["properties"]["campo"]["enum"] = dimensions
    props["ordenar"]["enum"] = ["", *sorted(set(measures) | set(dimensions))]
    return schema


class InvalidPlan(ValueError):
    pass


GROUP_IDENTITIES = {"municipio": "uf", "municipio_res": "uf_res", "municipio_hosp": "uf_hosp",
                    "hospital": "cnes", "procedimento": "codigo_proc"}


def missing_group_identities(plan):
    fixed = {f.campo for f in plan.filtros if f.op in ("igual", "em") and len(f.valores) == 1}
    return [identity for name, identity in GROUP_IDENTITIES.items()
            if name in plan.grupos and identity not in plan.grupos and identity not in fixed]


def typed_value(raw, kind):
    if not raw or len(raw) > 120:
        raise InvalidPlan("Valor de filtro vazio ou longo.")
    try:
        if kind == "codigo_cid":
            if not re.fullmatch(r"[A-Z][0-9]{2}(?:\.?[0-9A-Z])?", raw.upper()):
                raise ValueError
            return raw.upper().replace(".", "")
        if kind == "categoria_cid":
            if not re.fullmatch(r"[A-Z][0-9]{2}", raw.upper()):
                raise ValueError
            return raw.upper()
        if kind == "moeda":
            if not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", raw):
                raise ValueError
            value = float(raw.replace(",", "."))
            if not math.isfinite(value):
                raise ValueError
            return value
        if kind == "trimestre":
            value = int(raw)
            if not 1 <= value <= 4:
                raise ValueError
            return value
        if kind == "mes_civil":
            month = int(raw)
            if not 1 <= month <= 12:
                raise ValueError
            return month
        if kind == "inteiro":
            value = int(raw)
            if abs(value) >= 2**63:
                raise ValueError
            return value
        if kind == "booleano":
            return {"true": True, "false": False}[raw.lower()]
        if kind == "data":
            return date.fromisoformat(raw)
        if kind == "mes":
            date.fromisoformat(raw + "-01")
        return raw
    except (ValueError, KeyError) as exc:
        raise InvalidPlan(f"Valor incompatível com o tipo {kind}.") from exc


def predicate(f, item):
    expr = item.sql
    if f.op in ("nulo", "presente"):
        if f.valores:
            raise InvalidPlan("Teste de nulos espera lista vazia.")
        return (item.presence_of or expr) + (" IS NULL" if f.op == "nulo" else " IS NOT NULL"), []
    if f.op == "fora_intervalo":
        if f.campo not in {"ano", "ano_entrada", "ano_saida"} or len(f.valores) != 2:
            raise InvalidPlan("Fora do intervalo requer dois anos inclusivos em ordem.")
        start, end = (typed_value(v, item.kind) for v in f.valores)
        if start > end:
            raise InvalidPlan("O ano inicial deve preceder o final.")
        return f"{expr} NOT BETWEEN ? AND ?", [start, end]
    if not 1 <= len(f.valores) <= (30 if f.op in {"em", "nao_em"} else 1):
        raise InvalidPlan("Quantidade de valores incompatível com o operador.")
    values = [v if v == "" and item.kind == "texto" and f.op in {"diferente", "nao_em"}
              else typed_value(v, item.kind) for v in f.valores]
    if item.month_date and f.op in ("igual", "em", "min", "max"):
        # Bind native date ranges so DuckDB can prune row groups before aggregation.
        ranges = []
        for value in values:
            first = date.fromisoformat(value + "-01")
            last = first.replace(day=monthrange(first.year, first.month)[1])
            ranges.append((first, last))
        if f.op == "min":
            return f"{item.month_date} >= ?", [ranges[0][0]]
        if f.op == "max":
            return f"{item.month_date} <= ?", [ranges[0][1]]
        clauses = [f"{item.month_date} BETWEEN ? AND ?" for _ in ranges]
        return "(" + " OR ".join(clauses) + ")", [day for pair in ranges for day in pair]
    param = "?"
    if item.kind == "texto":
        expr = f"lower(strip_accents({expr}))"
        param = "lower(strip_accents(?))"
    if f.op in {"em", "nao_em"}:
        operator = "IN" if f.op == "em" else "NOT IN"
        return f"{expr} {operator} ({', '.join([param] * len(values))})", values
    if f.op == "prefixo":
        if item.kind != "texto":
            raise InvalidPlan("Prefixo requer texto.")
        return f"starts_with({expr}, {param})", values
    if f.op in ("maior", "menor") and item.kind not in {"inteiro", "moeda", "mes_civil", "trimestre"}:
        raise InvalidPlan("Comparação estrita requer um campo numérico.")
    operator = {"igual": "=", "diferente": "<>", "min": ">=", "max": "<=", "maior": ">", "menor": "<"}[f.op]
    return f"{expr} {operator} {param}", values


def compile_plan(plan: Plan, display_rows: int | None, supplementary_tables=(), *, partitions=(), aggregate_only=False):
    if plan.acao != "consultar" or plan.fonte not in BASE:
        raise InvalidPlan("Selecione uma fonte analítica.")
    fields, metrics = FIELDS[plan.fonte], METRICS[plan.fonte]
    secondary = [key.removeprefix("-") for key in plan.desempates]
    if (len(set(secondary)) != len(secondary) or any(k not in plan.grupos or k == plan.ordenar for k in secondary)
            or (secondary and (not plan.ordenar or plan.analise))):
        raise InvalidPlan("Desempates requerem ordenação principal e dimensões distintas presentes em grupos.")
    if "aih" in plan.grupos and plan.analise and plan.analise.operacao != "contar_grupos":
        raise InvalidPlan("Use contar_grupos para a chave de AIH.")
    if plan.analise:
        from .analytics import compile_analysis
        return compile_analysis(plan, display_rows, supplementary_tables)
    cuts = plan.cortes_idade
    if cuts or "faixa_idade" in plan.grupos or any(f.campo == "faixa_idade" for f in plan.filtros):
        if ("faixa_idade" not in fields or not 1 <= len(cuts) <= 20 or cuts != sorted(set(cuts))
                or cuts[0] < 1 or cuts[-1] > 150 or "faixa_idade" not in plan.grupos):
            raise InvalidPlan("Faixas de idade exigem agrupamento e cortes crescentes de 1 a 150 anos.")
        expr = "CASE WHEN i.IDADE IS NULL THEN NULL "
        for start, end in zip([0, *cuts], cuts):
            expr += f"WHEN i.IDADE < {end} THEN '{start}–{end-1}' "
        expr += f"ELSE '{cuts[-1]}+' END"
        fields = {**fields, "faixa_idade": replace(fields["faixa_idade"], sql=expr)}
    selected = plan.grupos + plan.medidas
    if not ((bool(plan.medidas or plan.grupos) and len(plan.medidas) <= 5) and len(plan.grupos) <= 4 and len(plan.filtros) <= 12):
        raise InvalidPlan("Número de campos fora dos limites.")
    if len(set(selected)) != len(selected):
        raise InvalidPlan("Remova a repetição de campos selecionados.")
    if any(k not in metrics for k in plan.medidas):
        raise InvalidPlan(f"Medidas permitidas para {plan.fonte}: {', '.join(metrics)}.")
    for key in set(plan.medidas) & LOOKUP_KEYS.keys():
        if plan.grupos or not any(f.campo in LOOKUP_KEYS[key] and f.op == "igual" for f in plan.filtros):
            raise InvalidPlan("A consulta de atributo cadastral requer uma chave exata e nenhum grupo.")
    if "diagnostico_nome" in plan.grupos or any(f.campo == "diagnostico_nome" for f in plan.filtros):
        raise InvalidPlan("Resolva o nome do diagnóstico antes de compilar.")
    fields_used = plan.grupos + [f.campo for f in plan.filtros]
    if "aih" in fields_used and (not aggregate_only or "aih" not in plan.grupos or any(f.campo == "aih" for f in plan.filtros)):
        raise InvalidPlan("A chave de AIH é usada somente para contagem agregada de grupos.")
    field_ops = {"igual_campo": "=", "diferente_campo": "<>"}
    for f in plan.filtros:
        if f.op in field_ops:
            if (len(f.valores) != 1 or f.campo == f.valores[0] or
                    not any({f.campo, f.valores[0]} <= domain for domain in COMPARABLE_FIELDS)):
                raise InvalidPlan("Compare dois campos distintos do mesmo domínio do catálogo.")
            fields_used.append(f.valores[0])
    if any(k not in fields for k in fields_used):
        raise InvalidPlan("Dimensão ou filtro incompatível com a fonte.")
    if plan.percentual_por:
        if "percentual_aihs" not in plan.medidas or not set(plan.percentual_por) < set(plan.grupos):
            raise InvalidPlan("O denominador por partição requer percentual_aihs e um subconjunto dos grupos.")
        partition = ", ".join(fields[k].sql for k in plan.percentual_por)
        metrics = {**metrics, "percentual_aihs": replace(metrics["percentual_aihs"],
                   sql=f"100.0 * count(*) / nullif(sum(count(*)) over (partition by {partition}), 0)")}
    if not 0 <= plan.top <= 500 or (plan.ordenar and plan.ordenar not in selected):
        raise InvalidPlan("Ordenação ou quantidade solicitada inválida.")
    if plan.top and (not plan.grupos or not plan.ordenar):
        raise InvalidPlan("Ranking requer grupos e ordenação explícita.")
    if plan.top_por and (len(set(plan.top_por)) != len(plan.top_por) or not set(plan.top_por) < set(plan.grupos)):
        raise InvalidPlan("Um ranking por grupo requer partições e uma dimensão adicional a classificar.")
    window_rank = bool(plan.top_por or plan.incluir_empates)
    if window_rank and (not plan.top or plan.ordenar not in plan.medidas):
        raise InvalidPlan("Rankings por partição ou com empates requerem top e uma medida de ordenação.")
    if plan.minimo_aihs and (plan.fonte != "internacoes" or not plan.grupos or not 1 <= plan.minimo_aihs < 2**63):
        raise InvalidPlan("O mínimo de AIHs se aplica por grupo na fonte de internações.")
    if identities := missing_group_identities(plan):
        raise InvalidPlan(f"Para distinguir homônimos, agrupe também por {', '.join(identities)}.")
    if plan.fonte == SOC and set(plan.medidas) - {"registros", "maior_pib_per_capita"}:
        single_year = any(f.campo == "ano" and f.op in ("igual","em") and len(f.valores) == 1 for f in plan.filtros)
        if not single_year and "ano" not in plan.grupos:
            raise InvalidPlan("Indicadores requerem um ano específico ou agrupamento por ano.")
    group_sql = {k: fields[k].sql for k in plan.grupos}
    raw_registry = "codigo_res" in group_sql and "municipio_res" in group_sql
    if raw_registry:
        for k in ("municipio_res", "uf_res"):
            if k in group_sql:
                group_sql[k] = group_sql[k].replace("mr.", "mr_raw.")
    expressions = [f"{group_sql[k]} AS {k}" for k in plan.grupos]
    expressions.extend(f"{metrics[k].sql} AS {k}" for k in plan.medidas)
    expressions.append("count(*) AS _base")
    for k in plan.medidas:
        if col := metrics[k].observed:
            expressions.append(f"count({col}) AS _validos_{k}")
    joins = {j for k in fields_used for j in fields[k].joins}
    lines = ["SELECT " + ", ".join(expressions), "FROM " + BASE[plan.fonte]]
    available_joins = {**JOINS, **dict(SUPPLEMENTARY_JOINS[t] for t in supplementary_tables)}
    lines.extend(sql for key, sql in available_joins.items() if key in joins)
    if raw_registry:
        lines.append("LEFT JOIN municipios mr_raw ON mr_raw.CO_MUNICIPIO_6D = i.MUNIC_RES")
    conditions, args = [], []
    if not plan.medidas:
        # An enumeration of observed values excludes missing codes and dictionary sentinels.
        explicit_nulls = {f.campo for f in plan.filtros if f.op == "nulo"}
        for k in plan.grupos:
            if k not in explicit_nulls:
                conditions.append(f"({fields[k].presence_of or group_sql[k]}) IS NOT NULL")
    percentile_filters = []
    for f in plan.filtros:
        if f.op in {"acima_percentil", "abaixo_percentil"}:
            percentile_filters.append(f)
            continue
        if f.op in field_ops:
            pair = [f.campo, f.valores[0]]
            if set(pair) == {"municipio_res", "municipio_hosp"}:
                # Names may coincide across UFs; administrative areas in the DF share a municipality.
                canonical = {k: f"(CASE WHEN {col} BETWEEN 530000 AND 539999 THEN 530010 ELSE {col} END)"
                             for k, col in (("municipio_res", "i.MUNIC_RES"), ("municipio_hosp", "h.MUNIC_MOV"))}
                left, right = (canonical[k] for k in pair)
            else:
                left, right = (fields[k].sql for k in pair)
            conditions.append(f"{left} {field_ops[f.op]} {right}")
            continue
        condition, values = predicate(f, fields[f.campo])
        conditions.append(condition)
        args.extend(values)
    if percentile_filters:
        if partitions:
            raise InvalidPlan("Percentis requerem a população integral antes da partição.")
        # All cutoffs use the same filtered population, before grouping or applying any percentile.
        scope_fields = {f.campo for f in plan.filtros}
        scope_fields.update(f.valores[0] for f in plan.filtros if f.op in field_ops)
        if not plan.medidas:
            scope_fields.update(plan.grupos)
        scope_joins = {j for k in scope_fields for j in fields[k].joins}
        population = "\n".join(["FROM " + BASE[plan.fonte],
                                *(sql for key,sql in available_joins.items() if key in scope_joins)])
        if raw_registry and not plan.medidas:
            population += "\nLEFT JOIN municipios mr_raw ON mr_raw.CO_MUNICIPIO_6D = i.MUNIC_RES"
        if conditions:
            population += " WHERE " + " AND ".join(conditions)
        population_args = args.copy()
        for f in percentile_filters:
            item = fields[f.campo]
            if item.kind not in {"inteiro", "moeda"} or len(f.valores) != 1:
                raise InvalidPlan("O percentil exige um campo numérico e um percentual entre 0 e 100.")
            percent = typed_value(f.valores[0], "moeda")
            if not 0 <= percent <= 100:
                raise InvalidPlan("Percentil fora de 0–100.")
            op = ">" if f.op == "acima_percentil" else "<"
            conditions.append(f"{item.sql} {op} (SELECT quantile_cont({item.sql}, ?) {population})")
            args.extend([percent / 100, *population_args])
    if conditions:
        lines.append("WHERE " + " AND ".join(conditions))
    if plan.grupos:
        lines.append("GROUP BY " + ", ".join(str(i + 1) for i in range(len(plan.grupos))))
        if plan.minimo_aihs:
            lines.append("HAVING count(*) >= ?")
            args.append(plan.minimo_aihs)
    if partitions:
        if plan.fonte != "procedimentos" or set(plan.medidas) != {"aihs_distintas"}:
            raise InvalidPlan("A partição requer contagem de AIHs distintas na fonte de procedimentos.")
        from .procedure_counts import partition_counts
        lines, args = partition_counts(lines, args, partitions, plan.grupos)
    if aggregate_only:
        return "\n".join(lines), args
    if plan.grupos:
        order = []
        if plan.ordenar:
            direction = "DESC" if plan.decrescente else "ASC"
            order.append(f"{plan.ordenar} {direction} NULLS LAST")
        for key, field in zip(plan.desempates, secondary):
            order.append(f"{field} {'DESC' if key.startswith('-') else 'ASC'} NULLS LAST")
        order.extend(f"{k} ASC NULLS LAST" for k in plan.grupos if k != plan.ordenar and k not in secondary)
        if window_rank:
            lines = ["SELECT * FROM (", *lines, ") AS grupos"]
            partition = "PARTITION BY " + ", ".join(plan.top_por) + " " if plan.top_por else ""
            rank_order = order[:1] if plan.incluir_empates else order
            func = "rank" if plan.incluir_empates else "row_number"
            lines.append(f"QUALIFY {func}() OVER ({partition}ORDER BY {', '.join(rank_order)}) <= ?")
            args.append(plan.top)
        lines.append("ORDER BY " + ", ".join([*plan.top_por, *order]))
    limits = [n for n in (display_rows + 1 if display_rows is not None else None,
                          plan.top if not window_rank else None) if n]
    if limits:
        lines.append(f"LIMIT {min(limits)}")
    return "\n".join(lines), args
