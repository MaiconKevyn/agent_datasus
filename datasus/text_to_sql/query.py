"""Execute one analytical SELECT on the application's read-only DuckDB connection."""
import json
import re
from contextlib import closing
from dataclasses import dataclass
from threading import Timer
from time import perf_counter

from ..database import validate_read


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    truncated: bool


def inspect_tree(node, check_rounding):
    if isinstance(node, list):
        for child in node:
            inspect_tree(child, check_rounding)
    elif isinstance(node, dict):
        if node.get("type") == "TABLE_FUNCTION":
            name = node.get("function", {}).get("function_name")
            if name not in {"unnest", "range", "generate_series"}:
                raise ValueError("Use as tabelas analíticas do dicionário.")
        if check_rounding and node.get("function_name") in {"+", "-", "*", "/"}:
            if any(child.get("function_name") == "round" for child in node.get("children", [])):
                raise ValueError("Preserve a precisão dos operandos até o resultado final.")
        for child in node.values():
            inspect_tree(child, check_rounding)


class QuerySession:
    def __init__(self, db, tables):
        self.db = db
        self.tables = tables
        self.elapsed = 0.0

    def run(self, sql, *, question=None):
        start = perf_counter()
        try:
            with closing(self.db.root.cursor()) as cursor:
                timer = Timer(self.db.settings.sql_timeout, cursor.interrupt)
                timer.start()
                try:
                    validate_read(cursor, sql)
                    if question is not None:
                        tree = json.loads(cursor.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
                        if tree.get("error"):
                            raise ValueError("O parser não reconheceu a consulta.")
                        inspect_tree(tree, not re.search(r"arredond|truncad|aproximad", question, re.I))
                        if {t.lower() for t in cursor.get_table_names(sql)} - self.tables:
                            raise ValueError("Consulte somente tabelas analíticas do dicionário.")
                    cursor.execute(sql)
                    columns = [col[0] for col in cursor.description]
                    limit = self.db.settings.display_rows
                    rows = cursor.fetchmany(limit + 1)
                    return QueryResult(columns, rows[:limit], len(rows) > limit)
                finally:
                    timer.cancel()
                    timer.join()
        finally:
            self.elapsed += perf_counter() - start
