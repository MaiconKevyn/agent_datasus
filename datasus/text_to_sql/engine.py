"""Local Text-to-SQL engine implementing the DATASUS chat contract."""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

import duckdb
from openai import APIError, OpenAI

from ..clarification import CHOICES, resolve_reply
from ..plan import InvalidPlan
from ..service import Conversation
from .formatting import display_value, scalar_answer
from .prompts import ANSWER_SYSTEM_PROMPT, SQL_SYSTEM_PROMPT
from .query import QuerySession
from .schema import SQL_SCHEMA, SQL_SCHEMA_COM_HISTORICO
from .value_linker import link_values

GEOGRAPHY = "Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?"
DICTIONARY = Path(__file__).with_name("sihrd9.md")


@dataclass
class ModelTurn:
    client: OpenAI
    elapsed: float = 0.0
    calls: int = 0

    def complete(self, model, system, user, schema=None):
        opts = {}
        if schema:
            opts["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "consulta", "strict": True, "schema": schema}}
        if model.startswith(("gpt-5", "gpt-6", "o3", "o4")):
            opts["reasoning_effort"] = "low"
        start = perf_counter()
        self.calls += 1
        try:
            response = self.client.chat.completions.create(
                model=model, store=False, messages=[{"role": "system", "content": system},
                                                    {"role": "user", "content": user}], **opts)
            text = response.choices[0].message.content
            if not text:
                raise ValueError("Resposta vazia do modelo.")
            return json.loads(re.sub(r"\\u0000([0-9a-fA-F]{2})", r"\\u00\1", text)) if schema else text.strip()
        finally:
            self.elapsed += perf_counter() - start


class TextToSQLAgent:
    def __init__(self, settings, db):
        self.db = db
        self.model = settings.model
        self.answer_model = settings.answer_model or self.model
        self.chat = Conversation()
        dictionary = DICTIONARY.read_text(encoding="utf-8")
        self.tables = set(re.findall(r"^### (\w+)  \(", dictionary, re.M))
        self.instructions = SQL_SYSTEM_PROMPT + "\n" + dictionary
        self.client = OpenAI(api_key=settings.api_key, timeout=settings.model_timeout, max_retries=0)

    def ask(self, question, parent=None):
        start = perf_counter()
        history = self.chat.read(parent)
        query = QuerySession(self.db, self.tables)
        llm = ModelTurn(self.client)
        status, answer, details, context = "erro", "", None, []
        token = parent
        try:
            choice = None
            if history and history[-1].get("esclarecimento"):
                choice = resolve_reply(question)
            if choice == "pendente":
                status, answer = "esclarecer", GEOGRAPHY
            else:
                question = choice or question
                status, answer, details, context = self._answer(question, history, query, llm)
                if details or status == "esclarecer":
                    turn = {"pergunta": question}
                    if details:
                        turn["sql"] = details["sql"]
                    else:
                        turn["esclarecimento"] = GEOGRAPHY
                    token = self.chat.append(history, turn)
        except APIError as exc:
            answer = f"Falha ao consultar o modelo (HTTP {getattr(exc, 'status_code', None) or 'sem conexão'})."
        except duckdb.InterruptException:
            answer = "A consulta excedeu o limite de tempo."
        except (duckdb.Error, InvalidPlan, ValueError, KeyError, TypeError):
            answer = "Não foi possível validar ou concluir a consulta."
        total = perf_counter() - start
        return {"estado": status, "resposta": answer, "turno": token, "contexto": context,
                "consulta": details, "opcoes": list(CHOICES) if status == "esclarecer" else [],
                "metricas": {"modelo_ms": round(llm.elapsed * 1000, 2), "chamadas": llm.calls,
                             "sql_ms": round(query.elapsed * 1000, 2), "total_ms": round(total * 1000, 2),
                             "app_ms": round((total - llm.elapsed - query.elapsed) * 1000, 2)}}

    def _answer(self, question, history, query, llm):
        user = f"Pergunta: {question}\n\n{link_values(query, question)}"
        schema = SQL_SCHEMA
        if history:
            schema = SQL_SCHEMA_COM_HISTORICO
            user += ("\n\nHistórico em ordem cronológica. Em acompanhamentos, preserve métrica, "
                     "período e filtros salvo alteração pedida. A escolha de uma perspectiva "
                     "completa o pedido que gerou o esclarecimento. Para assunto novo, ignore o histórico.\n"
                     + json.dumps(history, ensure_ascii=False))
        today = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        system = f"{self.instructions}\nData de referência em Brasília: {today}. Anos disponíveis: {self.db.periods}."
        feedback = ""
        for attempt in range(1, 4):
            plan = llm.complete(self.model, system, user + feedback, schema)
            if plan["esclarecer_geografia"]:
                return "esclarecer", GEOGRAPHY, None, []
            if not plan["answerable"]:
                return "fora", plan["refusal"], None, []
            sql = plan["sql"].strip()
            try:
                result = query.run(sql, question=question)
                break
            except (duckdb.BinderException, duckdb.CatalogException, duckdb.ParserException, InvalidPlan, ValueError) as exc:
                if attempt == 3:
                    raise
                feedback = f"\n\nCorrija a consulta abaixo mantendo o pedido e seus filtros.\n{sql}\nErro: {exc}"

        columns = result.columns
        details = {"linhas": result.rows, "colunas": columns, "rotulos": columns,
                   "sql": sql, "parametros": [], "truncado": result.truncated}
        if "cid_principal" in columns:
            codes = {row[columns.index("cid_principal")] for row in result.rows}
            details["diagnosticos"] = {str(c or ""): self.db.diagnoses.lookup(c) for c in codes}
        context = plan["assumptions"]
        if not result.rows:
            return "sem_registros", "Nenhum registro encontrado para o recorte solicitado.", details, context
        if len(result.rows) == 1 and all(v is None for v in result.rows[0]):
            return "insuficiente", "A consulta não encontrou valores informados para a medida solicitada.", details, context
        precision = {item["coluna"]: item["casas"] for item in plan.get("precisao_decimal", [])
                     if item["coluna"] in columns}
        displayed = result.rows
        if precision:
            displayed = [[display_value(value, precision.get(column)) for column, value in zip(columns, row)]
                         for row in result.rows]
            details["linhas_formatadas"] = displayed
        answer = scalar_answer(plan, result, attempt, precision.get(columns[0]))
        if answer is None:
            evidence = {"pergunta": question, "sql": sql, "colunas": columns, "amostra": displayed[:50],
                        "linhas_retornadas": len(result.rows), "truncado": result.truncated, "suposicoes": context}
            answer = llm.complete(self.answer_model, ANSWER_SYSTEM_PROMPT, json.dumps(evidence, ensure_ascii=False, default=str))
        return "respondido", answer, details, context
