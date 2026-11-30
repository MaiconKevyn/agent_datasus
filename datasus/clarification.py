"""A geographic clarification remains pending until the user identifies a perspective."""
import re
from dataclasses import dataclass

from .catalog import FIELDS, MONEY_COMPONENTS
from .database import normalized
from .plan import Filter, InvalidPlan

CHOICES = ("Local de residência", "Local do hospital")


def recurring_period_clarification(question, clarification):
    text = normalized(question)
    calendar = r"\b(?:trimestres?|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b"
    return bool(re.search(calendar, text) and re.search(r"\banos?\b", normalized(clarification)))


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

    def stated_perspective(self, question):
        """A role explicitly attached to this place already answers the clarification."""
        location_prefix = r"(?:(?:em|de|no|na|do|da|nos|nas|dos|das|estado|municipio|uf|cidade)\s+)*"
        place = re.sub("^" + location_prefix, "", normalized(self.place)).strip()
        if not place:
            return None
        suffix = r"\s+" + location_prefix + re.escape(place) + r"(?!\w)"
        text = normalized(question)
        residence = re.search(r"\b(?:residentes?|residencia|domiciliad[oa]s?)" + suffix, text)
        hospital = re.search(r"\b(?:hospitais|hospital|estabelecimentos?)" + suffix, text)
        if bool(residence) == bool(hospital):
            return None
        match = residence or hospital
        if re.search(r"\b(?:ou|nao)\s+(?:d[aeo]s?\s+)?$", text[:match.start()]):
            return None
        return CHOICES[0] if residence else CHOICES[1]

    def resolve(self, choice):
        return f"{self.question}\nRecorte escolhido para {self.place}: {choice}."

    def validate(self, choice, plan):
        suffix = "_res" if choice == CHOICES[0] else "_hosp"
        geo_fields = {f.campo for f in plan.filtros}
        if not any(k.endswith(suffix) for k in geo_fields):
            raise InvalidPlan(f"Aplique o filtro de {choice} escolhido para {self.place}.")


GEO_FIELDS = {"uf_res", "municipio_res", "codigo_res", "uf_hosp", "municipio_hosp"}


def detail_state_count(plan, question, display_rows):
    """A grouped AIH count can answer both readings of a total over named states."""
    if plan.fonte != "internacoes" or plan.medidas != ["aihs"] or plan.grupos or plan.top:
        return plan
    selections = [f for f in plan.filtros if f.campo in {"uf_res", "uf_hosp"}
                  and f.op == "em" and len(set(f.valores)) > 1]
    if len(selections) != 1 or len(set(selections[0].valores)) > display_rows:
        return plan
    combined = r"\b(junt[oa]s|somad[oa]s|em conjunto|total (?:combinado|conjunto|geral)|(?:so|apenas|somente) (?:o )?total|(?:um )?unico (?:valor|numero|total)|sem (?:separar|discriminar|detalhar|desagregar))\b"
    if re.search(combined, normalized(question)):
        return plan
    return plan.model_copy(update={"grupos": [selections[0].campo]})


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


def reconcile_cid_categories(plan, question, mentions=None):
    """A named three-character CID category includes its subcategories."""
    text = normalized(question)
    code = r"[a-z][0-9]{2}(?![a-z0-9]|\.[a-z0-9])"
    categories = set()
    pattern = rf"\bcategorias?\s+(?:(?:da?\s+)?cid[- ]?10\s*)?[:(]?\s*({code}(?:(?:\s*,\s*|\s+(?:e|ou)\s+){code})*)"
    for match in re.finditer(pattern, text):
        categories.update(token.upper() for token in re.findall(code, match[1]))
    # A disease named in the dictionary can denote a family of codes. A breakdown
    # by CID must keep the individual codes available inside that family.
    if "cid_principal" in plan.grupos and not re.search(r"\b(?:exat[oa]|exatamente|literal)\b", text):
        for codes in (mentions or {}).values():
            if len(codes) == 1 and len(codes[0]) == 3 and not re.search(rf"\b{re.escape(codes[0].lower())}\b", text):
                categories.add(codes[0])
    if not categories:
        return plan
    filters = []
    for f in plan.filtros:
        if f.campo == "cid_principal" and f.op in {"igual", "em"} and {v.upper() for v in f.valores} <= categories:
            f = f.model_copy(update={"campo": "categoria_cid"})
        filters.append(f)
    return plan.model_copy(update={"filtros": filters})


def clarify_recorded_amount(plan, question):
    """Show both populations for an average restricted to a recorded billing amount."""
    if plan.fonte != "internacoes" or plan.analise or plan.top or len(plan.medidas) != 1:
        return plan
    wording = normalized(question)
    if not re.search(r"\b(?:registrad|informad|lancad|preenchid)\w*\b", wording):
        return plan
    if re.search(r"\b(?:zero|zeros|nul[oa]s?|positiv[oa]s?|negativ[oa]s?|estritamente)\b", wording):
        return plan
    for field, _, _, mean in MONEY_COMPONENTS:
        if plan.medidas != [mean]:
            continue
        raw = FIELDS[plan.fonte][field].sql
        filters = [f for f in plan.filtros if f.campo == field
                   or (f.campo in FIELDS[plan.fonte] and FIELDS[plan.fonte][f.campo].presence_of == raw)]
        if filters and all(f.op == "presente" or
                           (f.campo != field and f.op == "igual" and f.valores == ["true"]) for f in filters):
            return plan.model_copy(update={"medidas": [mean + "_positivo", mean]})
    return plan


def reconcile_rank_scope(plan, wording):
    """Resolve 'em cada X' against dimensions already grounded by the proposed plan."""
    if not plan.top or not plan.medidas:
        return plan
    if plan.analise and plan.analise.operacao != "comparar_referencia":
        return plan
    candidates = set(plan.grupos) | {f.campo for f in plan.filtros}
    partitions = list(plan.top_por)
    for match in re.finditer(r"\bcada\s+(\w+)|\bpor\s+(uf|estado|ano|sexo|especialidade)\b", wording):
        term = match.group(1) or match.group(2)
        name = {"estado": "uf", "estabelecimento": "hospital"}.get(term, term)
        fields = [k for k in candidates if k == name or k in {name + suffix for suffix in ("_res", "_hosp", "_entrada", "_saida")}]
        if len(fields) == 1 and fields[0] not in partitions:
            partitions.append(fields[0])
    if not partitions or not set(plan.grupos).difference(partitions):
        return plan
    if plan.analise:
        if not re.search(r"\b(acima|abaixo|super[a-z]*|inferior[a-z]*|referencia|comparad[oa]s?|em relacao|em comparacao)\b", wording):
            raise InvalidPlan("A pergunta pede líderes por partição. Use analise=null e top_por com "
                              + ", ".join(partitions) + ". Só compare com uma referência se ela foi solicitada.")
    groups = list(dict.fromkeys([*plan.grupos, *partitions]))
    return plan.model_copy(update={"grupos": groups, "top_por": partitions})


def reconcile_group_request(plan, question):
    """Resolve explicit group qualifiers and the conventional treatment of co-leaders."""
    from .catalog import FIELDS, LOOKUP_KEYS, REGISTRIES
    wording = normalized(question)
    # Resolve the event used for an explicit year breakdown, independent of the measured outcome.
    roles = {name for name, term in (("ano_entrada", "entrada|admissao|internacao"),
                                      ("ano_saida", "saida|alta"))
             if re.search(r"\banos? (?:de|da|das) (?:" + term + r")\b", wording)}
    group_ranking = not plan.analise or plan.analise.operacao in {"acumulado_ate", "acumulado_atingir"}
    if len(roles) == 1 and group_ranking:
        right, = roles
        other = "ano_saida" if right == "ano_entrada" else "ano_entrada"
        if other in plan.grupos and right not in plan.grupos:
            plan = plan.model_copy(update={
                "grupos": [right if k == other else k for k in plan.grupos],
                "top_por": [right if k == other else k for k in plan.top_por],
                "percentual_por": [right if k == other else k for k in plan.percentual_por],
                "ordenar": right if plan.ordenar == other else plan.ordenar,
            })
    plan = reconcile_rank_scope(plan, wording)
    if (plan.fonte in REGISTRIES and plan.medidas == ["cadastrados"] and not plan.top
            and re.match(r"^(?:quant[oa]s? |qual (?:e )?(?:a quantidade|o numero|o total) )", wording)
            and not re.search(r"\b(por|cada|respectiv\w*|separad\w*|distribu\w*)\b", wording)):
        groups = [f.campo for f in plan.filtros if f.op == "em" and len(set(f.valores)) > 1]
        if re.search(r"em conjunto|somad[oa]s|total (?:conjunto|combinado)", wording):
            groups = []
        plan = plan.model_copy(update={"grupos": groups, "ordenar": "", "top_por": []})
    if plan.medidas and set(plan.medidas) <= LOOKUP_KEYS.keys() and not plan.top and not plan.analise:
        # A dimension fixed to a single key does not split a point lookup.
        fixed = {f.campo for f in plan.filtros if f.op in {"igual", "em"} and len(f.valores) == 1}
        if set(plan.grupos) <= fixed and all(fixed & LOOKUP_KEYS[m] for m in plan.medidas):
            filters = [f.model_copy(update={"op": "igual"}) if f.op == "em" and len(f.valores) == 1 else f
                       for f in plan.filtros]
            plan = plan.model_copy(update={"grupos": [], "ordenar": "", "filtros": filters})
    filters = list(plan.filtros)
    for key in plan.grupos:
        field = FIELDS.get(plan.fonte, {}).get(key)
        if not field or field.kind != "texto" or any(f.campo == key for f in filters):
            continue
        noun = key.replace("_", " ")
        if re.search(r"\b" + re.escape(noun) + r"\s+(?:informad|identificad|conhecid)[oa]s?\b", wording):
            filters.append(Filter(campo=key, op="presente", valores=[]))
    ties = plan.incluir_empates
    if plan.top == 1 and plan.top_por and plan.ordenar in plan.medidas:
        if not re.search(r"desempat|sem empates|(?:apenas|somente|escolha) (?:um|uma)\b", wording):
            ties = True
    partitions = plan.percentual_por
    if partitions and set(partitions) == set(plan.grupos) and len(plan.grupos) == 1:
        # A one-dimensional distribution has one common population.
        if "distribuicao" in wording and not re.search(r"dentro|em cada", wording):
            partitions = []
    if plan.analise and plan.analise.operacao == "media_movel":
        year = plan.analise.campo_tempo
        span = re.search(r"\b(?:de|entre)\s+((?:19|20)\d\d)\s*(?:a|até|ate|e|[–-])\s*((?:19|20)\d\d)\b", wording)
        if span and year:
            for op, value in zip(("min", "max"), span.groups()):
                if not any(f.campo == year and f.op == op and f.valores == [value] for f in filters):
                    filters.append(Filter(campo=year, op=op, valores=[value]))
    return plan.model_copy(update={"filtros": filters, "incluir_empates": ties, "percentual_por": partitions})
