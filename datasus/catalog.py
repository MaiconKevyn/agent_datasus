"""Reviewed SQL expressions. No identifier or expression supplied by the model is SQL."""
from dataclasses import dataclass

AIH, PROC, SOC = "internacoes", "procedimentos", "indicadores"
BASE = {AIH: "internacao i", PROC: "internacao_procedimento p", SOC: "socioeconomico s"}
GRAIN = {AIH: "AIHs", PROC: "vínculos AIH–procedimento", SOC: "registros município-ano"}


@dataclass(frozen=True)
class Item:
    label: str
    sql: str
    joins: tuple = ()
    kind: str = "texto"
    observed: str = ""
    month_date: str = ""


def number(label, sql, *joins):
    return Item(label, sql, joins, "inteiro")


def measure(label, sql, observed=""):
    return Item(label, sql, observed=observed)


METRICS = {
    AIH: {
        "aihs": measure("Internações (AIHs)", "count(*)"),
        "obitos": measure("AIHs com óbito", "CASE WHEN count(i.MORTE) > 0 THEN count(*) FILTER (WHERE i.MORTE) END", "i.MORTE"),
        "mortalidade": measure("Óbitos por 100 AIHs com desfecho informado (%)", "100.0 * count(*) FILTER (WHERE i.MORTE) / nullif(count(i.MORTE), 0)", "i.MORTE"),
        "media_dias": measure("Permanência média (dias)", "avg(i.DIAS_PERM)", "i.DIAS_PERM"),
        "total_dias": measure("Permanência total (dias)", "sum(i.DIAS_PERM)", "i.DIAS_PERM"),
        "valor_total": measure("Valor total das AIHs (R$)", "sum(i.VAL_TOT)", "i.VAL_TOT"),
        "valor_medio": measure("Valor médio por AIH (R$)", "avg(i.VAL_TOT)", "i.VAL_TOT"),
        "hospitais": measure("Estabelecimentos distintos com AIH", "count(distinct i.CNES)"),
    },
    PROC: {
        "vinculos": measure("Registros de procedimento", "count(*)"),
        "aihs_distintas": measure("AIHs distintas com procedimento", "count(distinct p.N_AIH)"),
        "codigos_distintos": measure("Códigos de procedimento distintos", "count(distinct p.PROC_REA)"),
    },
    SOC: {"registros": measure("Registros município-ano", "count(*)")},
}
for name, label, column in [
    ("populacao", "População registrada (pessoas)", "QT_POPULACAO"),
    ("leitos", "Leitos SUS informados", "QT_LEITOS_SUS"),
    ("medicos", "Médicos informados", "QT_MEDICOS"),
    ("nascidos_vivos", "Nascidos vivos registrados", "QT_NASCIDOS_VIVOS"),
    ("obitos_infantis", "Óbitos infantis registrados", "QT_OBITOS_INFANTIS"),
    ("obitos_transito", "Óbitos de trânsito registrados", "QT_OBITOS_TRANSITO"),
]:
    METRICS[SOC][name] = measure(label, f"sum(s.{column})", f"s.{column}")

ADMISSION_FIELDS = {
    "ano_entrada": number("Ano de entrada", "year(i.DT_INTER)"),
    "ano_saida": number("Ano de saída", "year(i.DT_SAIDA)"),
    "mes_entrada": Item("Mês de entrada (AAAA-MM)", "strftime(i.DT_INTER, '%Y-%m')", kind="mes", month_date="i.DT_INTER"),
    "mes_saida": Item("Mês de saída (AAAA-MM)", "strftime(i.DT_SAIDA, '%Y-%m')", kind="mes", month_date="i.DT_SAIDA"),
    "data_entrada": Item("Data de entrada", "i.DT_INTER", kind="data"),
    "data_saida": Item("Data de saída", "i.DT_SAIDA", kind="data"),
    "dias": number("Dias de permanência", "i.DIAS_PERM"),
    "uf_res": Item("UF de residência", "mr.SG_UF", ("res",)),
    "municipio_res": Item("Município de residência", "mr.NO_MUNICIPIO", ("res",)),
    "codigo_res": number("Código municipal de residência (6 dígitos)", "i.MUNIC_RES"),
    "uf_hosp": Item("UF do hospital", "mh.SG_UF", ("hospital", "local")),
    "municipio_hosp": Item("Município do hospital", "mh.NO_MUNICIPIO", ("hospital", "local")),
    "hospital": Item("Estabelecimento (nome)", "h.NO_HOSPITAL", ("hospital",)),
    "cnes": Item("CNES do estabelecimento", "i.CNES"),
    "sexo": Item("Sexo", "sx.DESCRICAO", ("sexo",)),
    "raca": Item("Raça/cor (dicionário)", "rc.DESCRICAO", ("raca",)),
    "carater": Item("Caráter da internação", "ci.DESCRICAO", ("carater",)),
    "especialidade": Item("Especialidade", "es.DESCRICAO", ("especialidade",)),
    "cid_principal": Item("CID principal (código)", "i.DIAG_PRINC"),
    "capitulo_cid": Item("Capítulo do diagnóstico principal", "cd.DS_CAPITULO", ("cid",)),
    "obito_registrado": Item("Óbito na AIH", "i.MORTE", kind="booleano"),
}
FIELDS = {
    AIH: ADMISSION_FIELDS,
    PROC: {
        **{k: Item(v.label, v.sql, ("admissao", *v.joins), v.kind, month_date=v.month_date) for k, v in ADMISSION_FIELDS.items()},
        "codigo_proc": Item("Código do procedimento", "p.PROC_REA"),
        "procedimento": Item("Nome do procedimento", "pr.NOME_PROC", ("procedimento",)),
    },
    SOC: {
        "ano": number("Ano do indicador", "s.NU_ANO"),
        "uf": Item("UF do município", "ms.SG_UF", ("municipio",)),
        "municipio": Item("Município do indicador", "ms.NO_MUNICIPIO", ("municipio",)),
        "codigo_municipio": number("Código do município (6 dígitos)", "s.CO_MUNICIPIO_6D"),
        "leitos_informados": number("Quantidade de leitos SUS no registro", "s.QT_LEITOS_SUS"),
    },
}
JOINS = {
    "admissao": "LEFT JOIN internacao i ON i.N_AIH = p.N_AIH",
    "res": "LEFT JOIN municipios mr ON mr.CO_MUNICIPIO_6D = i.MUNIC_RES",
    "hospital": "LEFT JOIN hospital h ON h.CNES = i.CNES",
    "local": "LEFT JOIN municipios mh ON mh.CO_MUNICIPIO_6D = h.MUNIC_MOV",
    "sexo": "LEFT JOIN sexo sx ON sx.SEXO = i.SEXO",
    "raca": "LEFT JOIN raca_cor rc ON rc.RACA_COR = i.RACA_COR",
    "carater": "LEFT JOIN car_int ci ON ci.CAR_INT = i.CAR_INT",
    "especialidade": "LEFT JOIN especialidade es ON es.ESPEC = i.ESPEC",
    "cid": "LEFT JOIN cid cd ON cd.CID = i.DIAG_PRINC",
    "procedimento": "LEFT JOIN procedimentos pr ON pr.PROC_REA = p.PROC_REA",
    "municipio": "LEFT JOIN municipios ms ON ms.CO_MUNICIPIO_6D = s.CO_MUNICIPIO_6D",
}


def vocabulary():
    def describe(items):
        return ", ".join(f"{k}={v.label}" for k, v in items.items())

    return "\n".join([
        *(f"{k} mede {describe(v)}." for k, v in METRICS.items()),
        f"internacoes agrupa/filtra por {describe(ADMISSION_FIELDS)}.",
        "procedimentos aceita os mesmos campos e codigo_proc, procedimento.",
        f"indicadores agrupa/filtra por {describe(FIELDS[SOC])}.",
    ])
