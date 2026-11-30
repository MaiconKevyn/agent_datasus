from collections import OrderedDict
from threading import Lock
from time import monotonic, perf_counter
from uuid import uuid4

import duckdb
from openai import APIError, APITimeoutError, AuthenticationError, NotFoundError, RateLimitError
from pydantic import ValidationError

from .clarification import CHOICES, PlaceChoice, clarify_recorded_amount, detail_state_count, keep_confirmed_scope, reconcile_cid_categories, reconcile_group_request, recurring_period_clarification, resolve_reply, scope_from
from .database import ScopeIssue
from .plan import InvalidPlan, missing_group_identities
from .planner import matching_measures
from .render import render


class ExpiredContext(Exception):
    pass


class Conversation:
    """Immutable parent turns allow independent follow-ups and concurrent tabs."""
    def __init__(self):
        self.turns = OrderedDict()
        self.lock = Lock()

    def read(self, token):
        if token is None:
            return []
        with self.lock:
            item = self.turns.get(token)
            if item is None or monotonic() - item[0] > 3600:
                raise ExpiredContext
            return item[1]

    def append(self, history, turn):
        with self.lock:
            token = uuid4().hex
            self.turns[token] = monotonic(), [*history[-2:], turn]
            while len(self.turns) > 256:
                self.turns.popitem(last=False)
            return token


class Agent:
    def __init__(self, planner, db):
        self.planner, self.db = planner, db
        self.chat = Conversation()

    def ask(self, question, parent=None):
        started = perf_counter()
        history = self.chat.read(parent)
        pending = None
        choice = None
        if history and (stored := history[-1].get("escolha_local")):
            pending = PlaceChoice(**stored)
            choice = resolve_reply(question)
            if choice == "pendente":
                elapsed = round((perf_counter() - started) * 1000, 2)
                return {
                    "estado": "esclarecer", "turno": parent,
                    "resposta": f"Para {pending.place}, escolha uma opção abaixo ou digite 1 para residência e 2 para hospital.",
                    "opcoes": list(CHOICES), "contexto": [], "consulta": None,
                    "metricas": {"modelo_ms": 0, "sql_ms": 0, "app_ms": elapsed, "total_ms": elapsed, "chamadas": 0},
                }
            if choice:
                question = pending.resolve(choice)
        new_choice = None
        confirmed = history[-1].get("local_confirmado") if history else None
        next_scope = None
        model_ms = sql_ms = calls = 0
        plan = correction = details = None
        context = []
        status, answer = "erro", "O plano de consulta não pôde ser validado."
        try:
            cid_matches = self.db.diagnoses.mentions(question)
            city_matches = self.db.coordinate_places(question)
            for attempt in range(2):
                t = perf_counter()
                calls += 1
                try:
                    context_for_plan = correction
                    if cid_matches:
                        context_for_plan = {**(correction or {}), "dicionario_cid": cid_matches}
                    if city_matches:
                        context_for_plan = {**(context_for_plan or {}), "municipios_cadastro": city_matches}
                    plan = self.planner.plan(question, history, context_for_plan)
                finally:
                    model_ms += (perf_counter() - t) * 1000
                t = perf_counter()
                try:
                    if plan.acao == "esclarecer_local":
                        if choice:
                            raise InvalidPlan("A escolha geográfica já foi confirmada. Use-a no filtro.")
                        new_choice = PlaceChoice.from_plan(plan.mensagem, question, history)
                        stated = new_choice.stated_perspective(question)
                        if stated and not attempt:
                            choice, pending, new_choice = stated, new_choice, None
                            correction = {"motivo": f"O pedido já liga {pending.place} a {choice}. Use esse recorte."}
                            continue
                        status, answer = "esclarecer", new_choice.message()
                        break
                    if (not attempt and plan.acao == "esclarecer"
                            and recurring_period_clarification(question, plan.mensagem)):
                        correction = {"motivo": "Reveja a consulta usando o calendário: um mês ou trimestre civil "
                                      "se aplica a todos os anos do recorte. Preserve um ano explícito ou já confirmado. "
                                      "Peça esclarecimento apenas se outro aspecto essencial continuar ambíguo."}
                        continue
                    if attempt == 0 and plan.acao in {"fora", "insuficiente"}:
                        if evidence := matching_measures(question):
                            correction = {"motivo": "Reavalie o requisito ausente com as capacidades da fonte: filtros individuais, medidas, grupos, "
                                          "contrastes e desempates. Use só combinações válidas; se faltar um requisito, explicite-o.",
                                          "capacidades_compativeis": evidence, "justificativa_anterior": plan.mensagem}
                            continue
                    if plan.acao != "consultar":
                        if not plan.mensagem.strip():
                            raise InvalidPlan("Resposta de esclarecimento vazia.")
                        status, answer = plan.acao, plan.mensagem
                        break
                    if choice:
                        pending.validate(choice, plan)
                        next_scope = scope_from(plan)
                    else:
                        plan, next_scope = keep_confirmed_scope(confirmed, question, plan)
                    plan = reconcile_cid_categories(plan, question, cid_matches)
                    plan = clarify_recorded_amount(plan, question)
                    plan = reconcile_group_request(plan, question)
                    plan = detail_state_count(plan, question, self.db.settings.display_rows)
                    if identities := missing_group_identities(plan):
                        plan = plan.model_copy(update={"grupos": [*plan.grupos, *identities]})
                    result = self.db.execute(plan)
                except InvalidPlan as exc:
                    if attempt:
                        raise
                    correction = {"plano": plan.model_dump(), "motivo": str(exc)}
                    continue
                finally:
                    sql_ms += (perf_counter() - t) * 1000
                status, answer, context, details = render(plan, result, self.db.periods, self.db.diagnoses, question)
                break
        except ScopeIssue as exc:
            status, answer = exc.status, exc.message
        except AuthenticationError:
            answer = "A OpenAI recusou a credencial configurada em OPENAI_API_KEY."
        except NotFoundError:
            answer = "O modelo definido em SQL_MODEL está indisponível para esta credencial."
        except RateLimitError:
            answer = "A API da OpenAI atingiu o limite de uso ou de requisições. Tente novamente após verificar a cota."
        except APITimeoutError:
            answer = "A API da OpenAI excedeu o tempo de resposta."
        except APIError as exc:
            answer = f"Falha na API da OpenAI (HTTP {getattr(exc, 'status_code', None) or 'sem conexão'})."
        except duckdb.InterruptException:
            answer = "A consulta excedeu o limite de tempo. Tente um recorte menor."
        except duckdb.OutOfMemoryException:
            answer = "A consulta excedeu a memória disponível para o DuckDB."
        except duckdb.Error:
            answer = "Falha ao consultar o DuckDB. Verifique a disponibilidade, o esquema e os recursos do banco."
        except InvalidPlan as exc:
            answer = f"Não foi possível validar o plano analítico. {exc}"
        except (ValidationError, ValueError):
            answer = "Não foi possível validar o plano analítico retornado pelo modelo."
        token = parent
        if status != "erro":
            turn = {"pergunta": question, "estado": status}
            if next_scope:
                turn["local_confirmado"] = next_scope
            elif status == "esclarecer" and confirmed and not new_choice:
                turn["local_confirmado"] = confirmed
            if new_choice:
                turn["escolha_local"] = {"place": new_choice.place, "question": new_choice.question}
            if plan and plan.acao == "consultar":
                turn["plano"] = plan.model_dump(exclude={"mensagem", "acao"})
            if status in {"esclarecer", "fora", "insuficiente"}:
                turn["observacao"] = answer
            token = self.chat.append(history, turn)
        total = (perf_counter() - started) * 1000
        return {"estado": status, "resposta": answer, "contexto": context, "consulta": details,
                "opcoes": list(CHOICES) if new_choice else [], "turno": token, "metricas": {"modelo_ms": round(model_ms, 2), "sql_ms": round(sql_ms, 2),
                "app_ms": round(max(0, total - model_ms - sql_ms), 2), "total_ms": round(total, 2),
                "chamadas": calls}}
