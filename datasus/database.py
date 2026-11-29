from contextlib import closing
from dataclasses import dataclass
from threading import Timer
import unicodedata

import duckdb

from . import cid10
from .plan import InvalidPlan, Plan, compile_plan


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
        self.root = duckdb.connect(str(settings.database), read_only=True, config={
            "enable_external_access": "false", "threads": "4", "memory_limit": "2GB",
            "max_temp_directory_size": "0B",
        })
        try:
            with closing(self.root.cursor()) as c:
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

    def check_scope(self, p):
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
                if f.campo not in fields or f.op not in ("igual","em","min","max"):
                    continue
                years = {int(v[:4]) for v in f.valores}
                if f.op == "min":
                    candidates = {y for y in candidates if y >= min(years)}
                elif f.op == "max":
                    candidates = {y for y in candidates if y <= max(years)}
                else:
                    candidates &= years
            if not candidates:
                raise ScopeIssue("fora", f"O recorte solicitado está fora dos anos disponíveis para {key}. Anos com registros: {', '.join(map(str, available))}.")

    def execute(self, plan: Plan):
        sql, args = compile_plan(plan, self.settings.display_rows)
        self.check_scope(plan)
        with closing(self.root.cursor()) as c:
            validate_read(c, sql)
            timer = Timer(self.settings.sql_timeout, c.interrupt)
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
