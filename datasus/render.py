from .catalog import FIELDS, GRAIN, METRICS, SOC

OPS = {"igual": "=", "em": "em", "min": "≥", "max": "≤", "prefixo": "começa por",
       "nulo": "sem informação", "presente": "com informação"}


def display(value, key=""):
    if key in {"ano", "ano_entrada", "ano_saida", "codigo_municipio", "codigo_res"} and value is not None:
        return str(value)
    if value is None:
        return "Sem informação"
    if isinstance(value, bool):
        return "Sim" if value else "Não"
    if isinstance(value, (int, float)):
        return (f"{value:,.2f}" if isinstance(value, float) else f"{value:,}").translate(str.maketrans(".,", ",."))
    return str(value)


def render(p, r, periods, diagnoses):
    items = FIELDS[p.fonte] | METRICS[p.fonte]
    keys = p.grupos + p.medidas
    data = [dict(zip(r.columns, row)) for row in r.rows]
    labels = [items[k].label for k in keys]
    values = [[row[k] for k in keys] for row in data]
    cid_names = {}

    def with_name(code):
        key = str(code or "")
        if key not in cid_names:
            cid_names[key] = diagnoses.lookup(code)
        info = cid_names[key]
        return f"{display(code)} ({info['nome']})"

    filters = []
    for f in p.filtros:
        terms = f.valores
        if f.campo == "cid_principal" and f.op in ("igual", "em"):
            terms = [with_name(code) for code in terms]
        filters.append(f"{items[f.campo].label} {OPS[f.op]} {' / '.join(terms)}".rstrip())
    if "cid_principal" in p.grupos:
        for row in data:
            with_name(row["cid_principal"])

    time_fields = set(p.grupos) | {f.campo for f in p.filtros}
    references = [ref for ref in ("entrada", "saida") if any(k.endswith("_" + ref) for k in time_fields)]
    if not references:
        references = ["indicador" if p.fonte == SOC else "entrada"]
    context = [f"Unidade de análise: {GRAIN[p.fonte]}."]
    for ref in references:
        years = periods[ref]
        year_text = (f"{years[0]}–{years[-1]}" if len(years) == years[-1] - years[0] + 1
                     else ", ".join(map(str, years)))
        context.append(f"Anos disponíveis ({ref}): {year_text}.")
        year_field = "ano" if ref == "indicador" else f"ano_{ref}"
        annual = [f for f in p.filtros if f.campo == year_field]
        if len(annual) == 2 and {f.op for f in annual} == {"min", "max"}:
            bounds = {f.op: int(f.valores[0]) for f in annual}
            first, last = bounds["min"], bounds["max"]
            covered = [y for y in years if first <= y <= last]
            if len(covered) < last - first + 1:
                context.append(f"Cobertura parcial de {first} a {last}. Anos com dados no período "
                               f"({ref}): {', '.join(map(str, covered))}.")
    context.extend(filters)
    if p.top:
        context.append(f"Ranking solicitado: {p.top} grupos por {items[p.ordenar].label}.")
    if p.fonte == "procedimentos" and p.grupos and "aihs_distintas" in p.medidas:
        context.append("Uma AIH pode aparecer em mais de um grupo de procedimentos.")
    if "cid_principal" in p.grupos and "obitos" in p.medidas:
        context.append("O ranking por contagem descreve os diagnósticos principais registrados nas AIHs com óbito."
                       if p.top and p.ordenar == "obitos" else
                       "O diagnóstico principal é o registrado na internação com óbito.")
        context.append("Estabelecer a causa do óbito requer informação específica sobre a causa de morte.")
    if cid_names:
        sources = sorted({info["fonte"] for info in cid_names.values()})
        context.append("Descrições dos diagnósticos: " + ", ".join(sources) + ".")
    preview = {"colunas": keys, "rotulos": labels, "linhas": values, "truncado": r.truncated,
               "sql": r.sql, "parametros": r.parameters}
    if cid_names:
        preview["diagnosticos"] = cid_names
    if not data or not any(row["_base"] for row in data):
        preview["linhas"] = []
        return "sem_registros", "Nenhum registro corresponde aos filtros utilizados.", context, preview

    for key in p.medidas:
        support = "_validos_" + key
        if data and support in data[0]:
            for row, vals in zip(data, values):
                if row[support] == 0:
                    vals[keys.index(key)] = None
            if any(row[support] < row["_base"] for row in data):
                context.append(f"{items[key].label}: há registros sem valor informado. O cálculo usa os valores disponíveis.")
    if all(all(row[len(p.grupos) + i] is None for i in range(len(p.medidas))) for row in values):
        return "insuficiente", "Há registros para este recorte, mas falta o valor necessário para calcular o indicador.", context, preview
    if not p.grupos:
        answer = "\n".join(f"{label}: {display(v)}." for label, v in zip(labels, values[0]))
    else:
        lines = []
        for row in values[:5]:
            parts = []
            for key, value in zip(p.grupos, row):
                formatted = with_name(value) if key == "cid_principal" else display(value, key)
                parts.append(f"{items[key].label}: {formatted}")
            group = " · ".join(parts)
            measures = ", ".join(f"{items[k].label}: {display(v)}" for k, v in zip(p.medidas, row[len(p.grupos):]))
            lines.append(f"{group} — {measures}.")
        answer = "\n".join(lines)
        if len(values) > 5:
            answer += "\nOs demais grupos exibidos estão nos detalhes da consulta."
    if r.truncated:
        context.append(f"Exibição limitada a {len(values)} grupos após agregação e ordenação.")
    return "respondido", answer, context, preview
