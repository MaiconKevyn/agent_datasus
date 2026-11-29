from calendar import monthrange
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from .catalog import BASE, FIELDS, JOINS, METRICS, SOC


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Filter(StrictModel):
    campo: str
    op: Literal["igual", "em", "min", "max", "prefixo", "nulo", "presente"]
    valores: list[str]


class Plan(StrictModel):
    acao: Literal["consultar", "esclarecer", "esclarecer_local", "fora", "insuficiente"]
    mensagem: str
    fonte: str
    medidas: list[str]
    grupos: list[str]
    filtros: list[Filter]
    ordenar: str
    decrescente: bool
    top: int
    mudanca_de_local: str = ""


def planner_schema():
    """Constrain identifier tokens during generation; compile_plan enforces source compatibility."""
    schema = Plan.model_json_schema()
    props = schema["properties"]
    # Required in OpenAI strict mode; old saved plans still parse with the empty default.
    props["mudanca_de_local"].pop("default", None)
    schema["required"] = list(props)
    measures = sorted(set().union(*METRICS.values()))
    dimensions = sorted(set().union(*FIELDS.values()))
    props["fonte"]["enum"] = ["", *BASE]
    props["medidas"]["items"]["enum"] = measures
    props["grupos"]["items"]["enum"] = dimensions
    schema["$defs"]["Filter"]["properties"]["campo"]["enum"] = dimensions
    props["ordenar"]["enum"] = ["", *sorted(set(measures) | set(dimensions))]
    return schema


class InvalidPlan(ValueError):
    pass


def typed_value(raw, kind):
    if not raw or len(raw) > 120:
        raise InvalidPlan("Valor de filtro vazio ou longo.")
    try:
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
        return expr + (" IS NULL" if f.op == "nulo" else " IS NOT NULL"), []
    if not 1 <= len(f.valores) <= (30 if f.op == "em" else 1):
        raise InvalidPlan("Quantidade de valores incompatível com o operador.")
    values = [typed_value(v, item.kind) for v in f.valores]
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
    if f.op == "em":
        return f"{expr} IN ({', '.join([param] * len(values))})", values
    if f.op == "prefixo":
        if item.kind != "texto":
            raise InvalidPlan("Prefixo requer texto.")
        return f"starts_with({expr}, {param})", values
    operator = {"igual": "=", "min": ">=", "max": "<="}[f.op]
    return f"{expr} {operator} {param}", values


def compile_plan(plan: Plan, display_rows: int):
    if plan.acao != "consultar" or plan.fonte not in BASE:
        raise InvalidPlan("Selecione uma fonte analítica.")
    fields, metrics = FIELDS[plan.fonte], METRICS[plan.fonte]
    selected = plan.grupos + plan.medidas
    if not (1 <= len(plan.medidas) <= 5 and len(plan.grupos) <= 4 and len(plan.filtros) <= 12):
        raise InvalidPlan("Número de campos fora dos limites.")
    if len(set(selected)) != len(selected):
        raise InvalidPlan("Remova a repetição de campos selecionados.")
    if any(k not in metrics for k in plan.medidas):
        raise InvalidPlan(f"Medidas permitidas para {plan.fonte}: {', '.join(metrics)}.")
    fields_used = plan.grupos + [f.campo for f in plan.filtros]
    if any(k not in fields for k in fields_used):
        raise InvalidPlan("Dimensão ou filtro incompatível com a fonte.")
    if not 0 <= plan.top <= 500 or (plan.ordenar and plan.ordenar not in selected):
        raise InvalidPlan("Ordenação ou quantidade solicitada inválida.")
    if plan.top and (not plan.grupos or not plan.ordenar):
        raise InvalidPlan("Ranking requer grupos e ordenação explícita.")
    for name, identity in (("municipio","uf"), ("municipio_res","uf_res"), ("municipio_hosp","uf_hosp"),
                           ("hospital","cnes"), ("procedimento","codigo_proc")):
        if name in plan.grupos and identity not in plan.grupos:
            fixed = any(f.campo == identity and f.op in ("igual","em") and len(f.valores) == 1 for f in plan.filtros)
            if not fixed:
                raise InvalidPlan(f"Para distinguir homônimos, agrupe {name} também por {identity}.")
    if plan.fonte == SOC and set(plan.medidas) != {"registros"}:
        single_year = any(f.campo == "ano" and f.op in ("igual","em") and len(f.valores) == 1 for f in plan.filtros)
        if not single_year and "ano" not in plan.grupos:
            raise InvalidPlan("Indicadores requerem um ano específico ou agrupamento por ano.")
    expressions = [f"{fields[k].sql} AS {k}" for k in plan.grupos]
    expressions.extend(f"{metrics[k].sql} AS {k}" for k in plan.medidas)
    expressions.append("count(*) AS _base")
    for k in plan.medidas:
        if col := metrics[k].observed:
            expressions.append(f"count({col}) AS _validos_{k}")
    joins = {j for k in fields_used for j in fields[k].joins}
    lines = ["SELECT " + ", ".join(expressions), "FROM " + BASE[plan.fonte]]
    lines.extend(sql for key, sql in JOINS.items() if key in joins)
    conditions, args = [], []
    for f in plan.filtros:
        condition, values = predicate(f, fields[f.campo])
        conditions.append(condition)
        args.extend(values)
    if conditions:
        lines.append("WHERE " + " AND ".join(conditions))
    if plan.grupos:
        lines.append("GROUP BY " + ", ".join(str(i + 1) for i in range(len(plan.grupos))))
        order = []
        if plan.ordenar:
            direction = "DESC" if plan.decrescente else "ASC"
            order.append(f"{plan.ordenar} {direction} NULLS LAST")
        order.extend(f"{k} ASC NULLS LAST" for k in plan.grupos if k != plan.ordenar)
        lines.append("ORDER BY " + ", ".join(order))
    lines.append(f"LIMIT {min(plan.top or display_rows + 1, display_rows + 1)}")
    return "\n".join(lines), args
