import csv
from io import StringIO
import re

from .catalog import FIELDS, GRAIN, LOOKUP_KEYS, METRICS, REGISTRIES, SOC

OPS = {"diferente": "≠", "nao_em": "fora da lista", "igual_campo": "igual ao campo", "diferente_campo": "diferente do campo",
       "acima_percentil": "acima do percentil", "abaixo_percentil": "abaixo do percentil", "fora_intervalo": "fora do intervalo inclusivo", "igual": "=", "em": "em", "min": "≥", "max": "≤", "maior": ">", "menor": "<", "prefixo": "começa por",
       "nulo": "sem informação", "presente": "com informação"}

HOSPITAL_EVENTS = {
    "obito_registrado": ("com pelo menos uma internação sem óbito no recorte", "com pelo menos um óbito registrado no recorte"),
    "uti": ("com pelo menos uma internação sem UTI no recorte", "com pelo menos uma internação com UTI no recorte"),
    "hospital_sem_obito_na_base": ("com pelo menos um óbito registrado na base", "sem nenhum óbito registrado na base"),
    "hospital_sem_uti_na_base": ("com pelo menos uma internação com UTI na base", "sem nenhuma internação com UTI na base"),
}

def display(value, key=""):
    if value is None and key.endswith("_positivo"):
        return "Sem cobrança positiva"
    if key in {"latitude", "longitude"} and value is not None:
        return str(value).replace(".", ",")
    if key in {"ano", "ano_entrada", "ano_saida", "codigo_municipio", "codigo_res"} and value is not None:
        return str(value)
    if value is None:
        return "Sem informação"
    if isinstance(value, bool):
        return "Sim" if value else "Não"
    if isinstance(value, (int, float)):
        return (f"{value:,.2f}" if isinstance(value, float) else f"{value:,}").translate(str.maketrans(".,", ",."))
    return str(value)


def render(p, r, periods, diagnoses, question=""):
    items = FIELDS[p.fonte] | METRICS[p.fonte]
    keys = p.grupos + p.medidas
    data = [dict(zip(r.columns, row)) for row in r.rows]
    labels = [items[k].label for k in keys]
    if p.medidas == ["hospitais"] and not p.grupos:
        events = [HOSPITAL_EVENTS[f.campo][f.valores[0].lower() == "true"] for f in p.filtros
                  if f.campo in HOSPITAL_EVENTS and f.op in {"igual", "em"} and len(f.valores) == 1]
        if events:
            labels = ["Hospitais distintos " + " e ".join(events)]
    if p.analise:
        from .analytics import columns
        output = columns(p)
        keys, labels = list(output), list(output.values())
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
        if f.op in {"igual_campo", "diferente_campo"}:
            terms = [items[k].label for k in terms]
        if f.campo == "cid_principal" and f.op in ("igual", "em"):
            terms = [with_name(code) for code in terms]
        filters.append(f"{items[f.campo].label} {OPS[f.op]} {' / '.join(terms)}".rstrip())
    if "cid_principal" in keys:
        for row in data:
            with_name(row["cid_principal"])

    time_fields = set(p.grupos) | {f.campo for f in p.filtros}
    references = [ref for ref in ("entrada", "saida") if any(k.endswith("_" + ref) for k in time_fields)]
    if not references and p.fonte not in REGISTRIES:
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
    for year in dict.fromkeys(re.findall(
            r"\b([12]\d{3})\s+(?:(?:está|é|tem cobertura)\s+)?(?:incomplet[oa]|parcial)\b", question, re.I)):
        context.append(f"O pedido informa que a cobertura de {year} é parcial.")
    context.extend(filters)
    if any(k + "_positivo" in p.medidas for k in p.medidas):
        context.append("A média de valores informados inclui zeros. A média com cobrança positiva considera "
                       "apenas valores maiores que zero. Grupos sem cobrança positiva não têm média nessa coluna.")
    if p.top and not p.analise:
        context.append(f"Ranking solicitado: {p.top} grupos por {items[p.ordenar].label}.")
        if p.top_por:
            context.append("Ranking separado por " + ", ".join(items[k].label for k in p.top_por) + ".")
        if p.incluir_empates:
            context.append("Empates no limite do ranking estão incluídos.")
    if p.minimo_aihs:
        context.append(f"Cada grupo deve ter pelo menos {p.minimo_aihs} AIHs.")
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
    if set(p.medidas) & LOOKUP_KEYS.keys() and data and data[0]["_base"] > 1:
        return "esclarecer", "A chave corresponde a vários registros. Especifique o código cadastral.", context, None
    registry_count = p.fonte in REGISTRIES and set(p.medidas) <= {"cadastrados", "ufs_distintas", "codigos_cadastrais_distintos", "regioes_distintas"}
    if not data or (not p.analise and not registry_count and not any(row["_base"] for row in data)):
        preview["linhas"] = []
        answer = "Nenhum registro corresponde aos filtros utilizados."
        if not p.grupos and set(p.medidas) <= {"aihs", "altas", "hospitais", "vinculos", "aihs_distintas", "codigos_distintos", "registros"}:
            answer += " " + " ".join(f"{label}: 0." for label in labels)
        return "sem_registros", answer, context, preview

    if p.analise or not p.medidas or len(values) > 50:
        # Compact, complete table in the public answer as well as the structured response.
        stream = StringIO()
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        counts = not p.analise and p.medidas == ["percentual_aihs"]
        writer.writerow([*labels, "Internações (AIHs)"] if counts else labels)
        for row, record in zip(values, data):
            cells = [with_name(v) if k == "cid_principal" and p.medidas else display(v, k)
                     for k, v in zip(keys, row)]
            if counts:
                cells.append(display(record["_base"]))
            writer.writerow(cells)
        answer = stream.getvalue().rstrip("\n")
        if r.truncated:
            answer += f"\nExibição limitada a {len(values)} grupos."
        elif len(values) > 50:
            answer += f"\nTotal de grupos apresentados: {display(len(values))}."
        if any(v is None for row in values for v in row):
            context.append("Sem informação indica valor nulo na coluna da base.")
        return "respondido", answer, context, preview

    for key in p.medidas:
        support = "_validos_" + key
        if data and support in data[0]:
            for row, vals in zip(data, values):
                if row[support] == 0:
                    vals[keys.index(key)] = None
            if not key.endswith("_positivo") and any(row[support] < row["_base"] for row in data):
                context.append(f"{items[key].label}: há registros sem valor informado. O cálculo usa os valores disponíveis.")
    if all(all(row[len(p.grupos) + i] is None for i in range(len(p.medidas))) for row in values):
        return "insuficiente", "Há registros para este recorte, mas falta o valor necessário para calcular o indicador.", context, preview
    if not p.grupos:
        answer = "\n".join(f"{label}: {display(v, key)}." for label, v, key in zip(labels, values[0], keys))
    else:
        lines = []
        for row, record in zip(values, data):
            parts = []
            for key, value in zip(p.grupos, row):
                formatted = with_name(value) if key == "cid_principal" else display(value, key)
                parts.append(f"{items[key].label}: {formatted}")
            group = " · ".join(parts)
            measures = ", ".join(f"{items[k].label}: {display(v, k)}" for k, v in zip(p.medidas, row[len(p.grupos):]))
            if p.medidas == ["percentual_aihs"]:
                measures += f" ({display(record['_base'])} AIHs)"
            lines.append(f"{group} — {measures}.")
        if (len(p.grupos) == 1 and p.medidas == ["aihs"]
                and not p.top and not r.truncated
                and any(f.campo == p.grupos[0] and f.op == "em" and len(set(f.valores)) > 1 for f in p.filtros)):
            total = sum(row["aihs"] for row in data)
            group_label = "das UFs selecionadas" if p.grupos[0] in {"uf_res", "uf_hosp"} else "dos grupos selecionados"
            lines.append(f"Total {group_label}: {display(total)} internações.")
        answer = "\n".join(lines)

    if r.truncated:
        limit_message = f"Exibição limitada a {len(values)} grupos após agregação e ordenação."
        context.append(limit_message)
        answer += "\n" + limit_message
    return "respondido", answer, context, preview
