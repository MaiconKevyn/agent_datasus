"""Exact distinct counts over disjoint admission-key ranges."""
def partition_counts(lines, args, bounds, groups):
    bounds = sorted(set(int(v) for v in bounds))
    clauses = [f"(N_AIH IS NULL OR N_AIH < {bounds[0]})",
               *(f"N_AIH >= {lo} AND N_AIH < {hi}" for lo, hi in zip(bounds, bounds[1:])),
               f"N_AIH >= {bounds[-1]}"]
    inner = "\n".join(lines)
    partials = []
    for where in clauses:
        sql = inner.replace("FROM internacao_procedimento p",
                            f"FROM (SELECT * FROM internacao_procedimento WHERE {where}) p")
        sql = sql.replace("JOIN internacao i ON", f"JOIN (SELECT * FROM internacao WHERE {where}) i ON")
        partials.append(sql)
    keys = ", ".join(groups)
    prefix = keys + ", " if keys else ""
    group_by = " GROUP BY " + keys if keys else ""
    return [f"SELECT {prefix}sum(aihs_distintas) AS aihs_distintas, sum(_base) AS _base FROM (",
            "\nUNION ALL\n".join(partials), ") partes" + group_by], args * len(clauses)
