from contextlib import closing
from dataclasses import dataclass
from functools import cached_property
import re
from tempfile import TemporaryDirectory
from threading import Timer
import unicodedata

import duckdb

from . import cid10
from .catalog import BED_SPECIALTIES, CATEGORY_DOMAINS, SUPPLEMENTARY_JOINS
from .plan import Filter, InvalidPlan, Plan, compile_plan


@dataclass
class Result:
    sql: str
    parameters: list
    columns: list
    rows: list
    truncated: bool


class ScopeIssue(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def normalized(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s.casefold()) if not unicodedata.combining(ch))


def validate_read(c, sql):
    statements = c.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise InvalidPlan("A consulta deve conter um único SELECT.")


class Database:
    def __init__(self, settings):
        self.settings = settings
        self.scratch = TemporaryDirectory(prefix="datasus-query-")
        self.root = duckdb.connect(str(settings.database), read_only=True, config={
            "enable_external_access": "false", "threads": "4", "memory_limit": "2GB",
            "max_temp_directory_size": "2GB", "temp_directory": self.scratch.name,
        })
        try:
            with closing(self.root.cursor()) as c:
                tables = {row[0] for row in c.execute("SHOW TABLES").fetchall()}
                self.supplementary_tables = tables & SUPPLEMENTARY_JOINS.keys()
                self.category_labels = {}
                for field, (table, code) in CATEGORY_DOMAINS.items():
                    if table in tables:
                        rows = c.execute(f"SELECT {code}, DESCRICAO FROM {table} WHERE DESCRICAO IS NOT NULL").fetchall()
                        self.category_labels[field] = {str(k): label.strip() for k, label in rows}
                self.diagnoses = cid10.load(c)
                self.periods = {}
                for key, sql in {
                    "entrada": "SELECT DISTINCT year(DT_INTER) FROM internacao",
                    "saida": "SELECT DISTINCT year(DT_SAIDA) FROM internacao",
                    "indicador": "SELECT DISTINCT NU_ANO FROM socioeconomico",
                }.items():
                    self.periods[key] = sorted(x for x, in c.execute(sql).fetchall() if x)
                self.outcomes_complete = c.execute(
                    "SELECT count(*) > 0 AND count(MORTE) = count(*) FROM internacao"
                ).fetchone()[0]
                self.cities = {}
                for name, uf in c.execute("SELECT NO_MUNICIPIO, SG_UF FROM municipios").fetchall():
                    if name and uf:
                        self.cities.setdefault(normalized(name), set()).add(uf)
                if not all(self.periods.values()):
                    raise ValueError("Sem anos de referência.")
        except Exception:
            self.close()
            raise

    def close(self):
        self.root.close()
        self.scratch.cleanup()

    @cached_property
    def age_profile_supported(self):
        # Raw SIH files can encode days/months directly. Check the normalized extract contract.
        bounds = {0: (0, 0), 2: (0, 1), 3: (0, 1), 4: (0, 99), 5: (100, 150)}
        with closing(self.root.cursor()) as cursor:
            profile = cursor.execute("SELECT COD_IDADE, min(IDADE), max(IDADE) FROM internacao "
                                     "WHERE IDADE IS NOT NULL GROUP BY COD_IDADE").fetchall()
        return bool(profile) and all(code in bounds and low >= bounds[code][0] and high <= bounds[code][1]
                                     for code, low, high in profile)

    @cached_property
    def procedure_partitions(self):
        # Sampling only chooses split points. Every input row belongs to exactly one range.
        with closing(self.root.cursor()) as cur:
            n = cur.execute("SELECT count(*) FROM internacao_procedimento").fetchone()[0]
            buckets = min(128, (n + 3_999_999) // 4_000_000)
            if buckets < 2:
                return []
            quantiles = [k / buckets for k in range(1, buckets)]
            return cur.execute("SELECT approx_quantile(N_AIH, ?::FLOAT[]) "
                               "FROM internacao_procedimento USING SAMPLE SYSTEM (1 PERCENT) REPEATABLE (7)",
                               [quantiles]).fetchone()[0] or []

    @cached_property
    def max_city_words(self):
        return max((len(name.split()) for name in self.cities), default=0)

    def coordinate_places(self, question):
        """Find complete municipal names for coordinate lookups, with all matching states."""
        wording = normalized(question)
        if not re.search(r"\b(?:latitudes?|longitudes?|coordenadas?)\b", wording):
            return {}
        words = re.findall(r"[\w'-]+", wording)
        places = {}
        start = 0
        while start < len(words):
            end = min(len(words), start + self.max_city_words)
            while end > start:
                name = " ".join(words[start:end])
                if name in self.cities:
                    places[name] = sorted(self.cities[name])
                    break
                end -= 1
            start = max(start + 1, end)
        return places

    def check_scope(self, p):
        fields = {*p.grupos, *p.medidas, *(f.campo for f in p.filtros)}
        if fields & {"idade", "idade_media", "idade_maxima", "idade_minima", "idade_mediana", "faixa_idade"} and not self.age_profile_supported:
            raise ScopeIssue("insuficiente", "O perfil de idade deste arquivo não confirma o registro em anos completos.")
        if (p.analise and p.analise.operacao == "taxa_municipal_quantis"
                and p.analise.municipal.ano not in self.periods["indicador"]):
            raise ScopeIssue("fora", "O ano do indicador municipal está fora da cobertura disponível.")
        for f in p.filtros:
            if f.campo in {"municipio_res", "municipio_hosp", "municipio"} and f.op in ("igual", "em"):
                uf_field = {"municipio_res": "uf_res", "municipio_hosp": "uf_hosp", "municipio": "uf"}[f.campo]
                if not any(other.campo == uf_field and other.op in ("igual","em") for other in p.filtros):
                    for city in f.valores:
                        states = self.cities.get(normalized(city), set())
                        if len(states) > 1:
                            raise ScopeIssue("esclarecer", f"Em qual UF fica {city}? O cadastro contém esse nome em {', '.join(sorted(states))}.")
        for key, fields in (("indicador", {"ano"}), ("entrada", {"ano_entrada","mes_entrada","data_entrada"}),
                            ("saida", {"ano_saida","mes_saida","data_saida"})):
            available = self.periods[key]
            candidates = set(available)
            for f in p.filtros:
                if f.campo not in fields or f.op not in ("igual","em","min","max","maior","menor"):
                    continue
                years = {int(v[:4]) for v in f.valores}
                if f.op == "maior":
                    candidates = {y for y in candidates if y > int(f.valores[0])}
                elif f.op == "menor":
                    candidates = {y for y in candidates if y < int(f.valores[0])}
                elif f.op == "min":
                    candidates = {y for y in candidates if y >= min(years)}
                elif f.op == "max":
                    candidates = {y for y in candidates if y <= max(years)}
                else:
                    candidates &= years
            if not candidates:
                raise ScopeIssue("fora", f"O recorte solicitado está fora dos anos disponíveis para {key}. Anos com registros: {', '.join(map(str, available))}.")

    def category_label(self, field, raw):
        """Resolve a code or an abbreviated label only when the dictionary supports it."""
        labels = self.category_labels[field]
        term = normalized(raw.strip())
        if raw.strip() in labels:
            return labels[raw.strip()]
        dimension_words = set(field.split("_"))
        candidates = set()
        for label in labels.values():
            full = normalized(label)
            if full == term:
                return label
            # Dropping the dimension noun preserves qualifiers such as "sem" and "não".
            if term and " ".join(w for w in full.split() if w not in dimension_words) == term:
                candidates.add(label)
        if len(candidates) > 1:
            raise ScopeIssue("esclarecer", f"Qual categoria de {field}? Opções: {', '.join(sorted(candidates))}.")
        return next(iter(candidates), raw)

    def resolve_filters(self, plan):
        filters = []
        for f in plan.filtros:
            if f.campo in self.category_labels and f.op in {"igual", "em", "diferente", "nao_em"}:
                f = f.model_copy(update={"valores": [self.category_label(f.campo, v) for v in f.valores]})
            if f.campo == "capitulo_cid" and f.op == "igual" and len(f.valores) == 1 and re.fullmatch("[a-zA-Z]", f.valores[0]):
                tables = ["cid"] + (["cid_manuais"] if "cid_manuais" in self.supplementary_tables else [])
                labels_sql = " UNION ".join(f"SELECT DS_CAPITULO FROM {t} WHERE starts_with(CID, ?) AND DS_CAPITULO IS NOT NULL" for t in tables)
                with closing(self.root.cursor()) as cur:
                    labels = [v[0] for v in cur.execute(labels_sql, [f.valores[0].upper()] * len(tables)).fetchall()]
                if len(labels) != 1:
                    raise ScopeIssue("esclarecer", "Qual o título do capítulo CID? A letra informada não identifica um capítulo único no cadastro.")
                f = f.model_copy(update={"valores": labels})
            if f.campo == "especialidade" and f.op in {"igual", "em"}:
                values = [v.strip() for v in f.valores]
                if all(v.isascii() and v.isdigit() for v in values):
                    f = Filter(campo="codigo_leito", op=f.op, valores=values)
                else:
                    labels = [BED_SPECIALTIES.get(int(v), f"Código {v}") if re.fullmatch(r"[0-9]{1,3}", v) else v
                              for v in values]
                    f = f.model_copy(update={"valores": labels})
            if f.campo == "cid_principal" and f.op in {"igual", "em", "prefixo"}:
                values = [v.strip().upper() for v in f.valores]
                f = f.model_copy(update={"valores": [v.replace(".", "") if re.fullmatch(r"[A-Z][0-9]{2}\.[0-9A-Z]", v)
                                                    else v for v in values]})
            if f.campo != "diagnostico_nome":
                filters.append(f)
                continue
            if f.op != "igual" or len(f.valores) != 1:
                raise InvalidPlan("A busca por nome de diagnóstico requer um termo exato.")
            codes = self.diagnoses.resolve(f.valores[0])
            if len(codes) != 1:
                raise ScopeIssue("esclarecer", "Qual é o código CID-10? O termo não identifica um único diagnóstico no dicionário.")
            code, = codes
            filters.append(Filter(campo="categoria_cid" if len(code) == 3 else "cid_principal",
                                  op="igual", valores=[code]))
        return plan.model_copy(update={"filtros": filters})

    def execute(self, plan: Plan):
        plan = self.resolve_filters(plan)
        partitioned = plan.fonte == "procedimentos" and plan.medidas == ["aihs_distintas"] and not plan.analise
        has_cutoff = any(f.op in {"acima_percentil", "abaixo_percentil"} for f in plan.filtros)
        bounds = self.procedure_partitions if partitioned and not has_cutoff else []
        sql, args = compile_plan(plan, self.settings.display_rows, self.supplementary_tables, partitions=bounds)
        self.check_scope(plan)
        with closing(self.root.cursor()) as c:
            validate_read(c, sql)
            timeout = self.settings.partition_timeout if bounds else self.settings.sql_timeout
            timer = Timer(timeout, c.interrupt)
            timer.daemon = True
            timer.start()
            try:
                result = c.execute(sql, args)
                columns = [col[0] for col in result.description]
                rows = result.fetchall()
            finally:
                timer.cancel()
                timer.join()
        cap = self.settings.display_rows
        return Result(sql, args, columns, rows[:cap], len(rows) > cap)
