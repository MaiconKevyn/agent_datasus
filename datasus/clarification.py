"""A geographic clarification remains pending until the user identifies a perspective."""
import re
from dataclasses import dataclass

from .database import normalized
from .plan import Filter, InvalidPlan

CHOICES = ("Local de residência", "Local do hospital")


def resolve_reply(text):
    answer = normalized(text).strip(" .!?")
    if answer in {"sim", "s", "ok", "certo", "isso", "isso mesmo"}:
        return "pendente"
    if answer in {"1", "1a", "primeira", "a primeira", "residencia", "residentes", "local de residencia"}:
        return CHOICES[0]
    if answer in {"2", "2a", "segunda", "a segunda", "hospital", "hospitais", "local do hospital"}:
        return CHOICES[1]
    return None  # Free text can refine the request or start a new subject.


@dataclass(frozen=True)
class PlaceChoice:
    place: str
    question: str

    @classmethod
    def from_plan(cls, mention, question, history):
        place = mention.strip()
        # A new question normally names the place itself. A short follow-up may refer
        # to a place from the immediately preceding user turn.
        texts = [question]
        if history and len(question.split()) <= 5:
            texts.append(history[-1]["pergunta"])
        pattern = r"(?<!\w)" + re.escape(normalized(place)) + r"(?!\w)"
        if not (1 < len(place) <= 100 and any(c.isalpha() for c in place)
                and any(re.search(pattern, normalized(text)) for text in texts)):
            raise InvalidPlan("Esclarecimento geográfico requer um lugar citado literalmente. Sem lugar solicitado, consulte toda a base.")
        return cls(place, question)

    def message(self):
        return f"Para {self.place}, escolha o recorte da consulta: local de residência da pessoa ou local do hospital."

    def resolve(self, choice):
        return f"{self.question}\nRecorte escolhido para {self.place}: {choice}."

    def validate(self, choice, plan):
        suffix = "_res" if choice == CHOICES[0] else "_hosp"
        geo_fields = {f.campo for f in plan.filtros}
        if not any(k.endswith(suffix) for k in geo_fields):
            raise InvalidPlan(f"Aplique o filtro de {choice} escolhido para {self.place}.")


GEO_FIELDS = {"uf_res", "municipio_res", "codigo_res", "uf_hosp", "municipio_hosp"}


def scope_from(plan):
    return {"fonte": plan.fonte, "medidas": plan.medidas,
            "filtros": [f.model_dump() for f in plan.filtros if f.campo in GEO_FIELDS]}


def keep_confirmed_scope(prior, question, plan):
    """Keep the user's chosen population when regrouping the same measure."""
    if not prior or prior["fonte"] != plan.fonte or not set(prior["medidas"]).intersection(plan.medidas):
        return plan, None
    if plan.mudanca_de_local:
        if normalized(plan.mudanca_de_local) not in normalized(question):
            raise InvalidPlan("Cite a solicitação atual que altera a população ou deixe mudanca_de_local vazia.")
        return plan, scope_from(plan) if any(f.campo in GEO_FIELDS for f in plan.filtros) else None
    retained = [Filter.model_validate(f) for f in prior["filtros"]]
    proposed = [f for f in plan.filtros if f.campo in GEO_FIELDS]
    for f in proposed:
        if f not in retained and any(normalized(v) in normalized(question) for v in f.valores):
            raise InvalidPlan("Há um novo filtro geográfico citado. Preencha mudanca_de_local para aplicá-lo.")
    filters = [f for f in plan.filtros if f.campo not in GEO_FIELDS] + retained
    return plan.model_copy(update={"filtros": filters}), prior
