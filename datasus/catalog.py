"""Reviewed SQL expressions. No identifier or expression supplied by the model is SQL."""
from dataclasses import dataclass, replace

AIH, PROC, SOC = "internacoes", "procedimentos", "indicadores"
BASE = {AIH: "internacao i", PROC: "internacao_procedimento p", SOC: "socioeconomico s"}
MUNICIPAL_INDICATORS = {
    "pib_per_capita": ("PIB per capita", "VL_PIB_PERCAPITA"),
    "populacao": ("População", "QT_POPULACAO"),
    "leitos": ("Leitos SUS", "QT_LEITOS_SUS"),
    "medicos_por_mil": ("Médicos por mil habitantes", "VL_MEDICOS_1000"),
}
# Small reference dimensions with canonical codes and descriptions.
CATEGORY_DOMAINS = {
    "complexidade": ("complexidade", "COMPLEX"), "carater": ("car_int", "CAR_INT"),
    "sexo": ("sexo", "SEXO"), "raca": ("raca_cor", "RACA_COR"), "tipo_uti": ("marca_uti", "MARCA_UTI"),
}
COMPARABLE_FIELDS = (
    {"uf_res", "uf_hosp"}, {"municipio_res", "municipio_hosp"}, {"codigo_res", "codigo_hosp"},
    {"cid_principal", "cid_secundario"}, {"data_entrada", "data_saida"}, {"ano_entrada", "ano_saida"},
    {"mes_entrada", "mes_saida"}, {"mes_civil_entrada", "mes_civil_saida"},
    {"trimestre_civil_entrada", "trimestre_civil_saida"},
    {"valor_aih", "valor_uti", "valor_servico_hospitalar", "valor_servico_profissional"},
)
GRAIN = {AIH: "AIHs", PROC: "vínculos AIH–procedimento", SOC: "registros município-ano"}


@dataclass(frozen=True)
class Item:
    label: str
    sql: str
    joins: tuple = ()
    kind: str = "texto"
    observed: str = ""
    month_date: str = ""
    presence_of: str = ""


def number(label, sql, *joins):
    return Item(label, sql, joins, "inteiro")


def measure(label, sql, observed=""):
    return Item(label, sql, observed=observed)


# SIHRD9 uses the AIH bed classification here. The CNES reference has different codes.
BED_SPECIALTIES = {
    1: "Cirúrgico", 2: "Obstétrico", 3: "Clínico", 4: "Crônicos", 5: "Psiquiatria",
    6: "Pneumologia sanitária", 7: "Pediátrico", 8: "Reabilitação", 9: "Leito dia / cirúrgico",
    10: "Leito dia / AIDS", 11: "Leito dia / fibrose cística",
    12: "Leito dia / intercorrência pós-transplante", 13: "Leito dia / geriatria",
    14: "Leito dia / saúde mental", 17: "Não documentado", 87: "Saúde mental (longa permanência)",
}
BED_LABEL = ("CASE i.ESPEC " + " ".join(f"WHEN {code} THEN '{label}'" for code, label in BED_SPECIALTIES.items())
             + " ELSE 'Código ' || cast(i.ESPEC as varchar) END")
SECONDARY_CODES = ["i.DIAG_SECUN", *(f"i.DIAGSEC{n}" for n in range(1, 10))]
HAS_SECONDARY = "(" + " OR ".join(f"coalesce(trim({col}), '') NOT IN ('', '0000')" for col in SECONDARY_CODES) + ")"


METRICS = {
    AIH: {
        "aihs": measure("Internações (AIHs)", "count(*)"),
        "altas": measure("Saídas hospitalares registradas (AIHs com data de saída)", "count(i.DT_SAIDA)"),
        "obitos": measure("AIHs com óbito", "CASE WHEN count(i.MORTE) > 0 THEN count(*) FILTER (WHERE i.MORTE) END", "i.MORTE"),
        "uso_uti": measure("Internações com UTI", "count(*) FILTER (WHERE i.MARCA_UTI > 0)"),
        "taxa_uti": measure("Internações com UTI por 100 AIHs (%)", "100.0 * count(*) FILTER (WHERE i.MARCA_UTI > 0) / nullif(count(*), 0)"),
        "mortalidade": measure("Óbitos por 100 AIHs com desfecho informado (%)", "100.0 * count(*) FILTER (WHERE i.MORTE) / nullif(count(i.MORTE), 0)", "i.MORTE"),
        "media_dias": measure("Permanência média (dias)", "avg(i.DIAS_PERM)", "i.DIAS_PERM"),
        "mediana_dias": measure("Mediana dos dias de permanência", "median(i.DIAS_PERM)", "i.DIAS_PERM"),
        "max_dias": measure("Maior permanência registrada por internação (dias)", "max(i.DIAS_PERM)", "i.DIAS_PERM"),
        "total_dias": measure("Permanência total (dias)", "sum(i.DIAS_PERM)", "i.DIAS_PERM"),
        "idade_media": measure("Idade média registrada (anos)", "avg(i.IDADE)", "i.IDADE"),
        "idade_maxima": measure("Maior idade registrada (anos)", "max(i.IDADE)", "i.IDADE"),
        "idade_minima": measure("Menor idade registrada (anos)", "min(i.IDADE)", "i.IDADE"),
        "idade_mediana": measure("Idade mediana registrada (anos)", "median(i.IDADE)", "i.IDADE"),
        "percentual_aihs": measure("Percentual do total de AIHs no recorte (%)", "100.0 * count(*) / nullif(sum(count(*)) over (), 0)"),
        "valor_maximo": measure("Maior valor nominal de uma AIH (R$)", "max(i.VAL_TOT)", "i.VAL_TOT"),
        "valor_mediano": measure("Valor mediano das AIHs (R$)", "median(i.VAL_TOT)", "i.VAL_TOT"),
        "profissional_maximo": measure("Maior valor de serviços profissionais por AIH (R$)", "max(i.VAL_SP)", "i.VAL_SP"),
        "servico_hospitalar_medio": measure("Valor médio de serviços hospitalares por AIH com VAL_SH informado (R$)", "avg(i.VAL_SH)", "i.VAL_SH"),
        "custo_dia_calendario": measure("Média dos valores por dia-calendário de cada AIH (R$)",
                                        "avg(i.VAL_TOT / (date_diff('day', i.DT_INTER, i.DT_SAIDA) + 1)) FILTER (WHERE i.DT_SAIDA >= i.DT_INTER)",
                                        "CASE WHEN i.DT_SAIDA >= i.DT_INTER THEN i.VAL_TOT END"),
        "profissional_total": measure("Total de serviços profissionais (R$)", "cast(sum(cast(i.VAL_SP as decimal(18,2))) as double)", "i.VAL_SP"),
        "valor_total": measure("Valor total das AIHs (R$)", "cast(sum(cast(i.VAL_TOT as decimal(18,2))) as double)", "i.VAL_TOT"),
        "valor_medio": measure("Valor médio por AIH (R$)", "avg(i.VAL_TOT)", "i.VAL_TOT"),
        "hospitais": measure("Estabelecimentos distintos com AIH", "count(distinct i.CNES)"),
    },
    PROC: {
        "vinculos": measure("Registros de procedimento", "count(*)"),
        "aihs_distintas": measure("AIHs distintas com procedimento", "count(distinct p.N_AIH)"),
        "codigos_distintos": measure("Códigos de procedimento distintos", "count(distinct p.PROC_REA)"),
    },
    SOC: {
        "registros": measure("Registros município-ano", "count(*)"),
        "maior_pib_per_capita": measure("Maior PIB per capita municipal observado (R$)", "max(s.VL_PIB_PERCAPITA)", "s.VL_PIB_PERCAPITA"),
        "media_medicos_por_mil": measure("Média simples das taxas municipais de médicos por mil habitantes",
                                         "avg(s.VL_MEDICOS_1000)", "s.VL_MEDICOS_1000"),
        "maior_taxa_infantil": measure("Maior taxa municipal registrada de mortalidade infantil por mil nascidos vivos",
                                       "max(s.VL_MORT_INFANTIL)", "s.VL_MORT_INFANTIL"),
    },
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
    "trimestre_civil_entrada": Item("Trimestre civil da entrada (1–4)", "quarter(i.DT_INTER)", kind="trimestre"),
    "trimestre_civil_saida": Item("Trimestre civil da saída (1–4)", "quarter(i.DT_SAIDA)", kind="trimestre"),
    "data_entrada": Item("Data de entrada", "i.DT_INTER", kind="data"),
    "data_saida": Item("Data de saída", "i.DT_SAIDA", kind="data"),
    "mes_civil_entrada": Item("Mês de entrada em qualquer ano (1–12)", "month(i.DT_INTER)", kind="mes_civil"),
    "mes_civil_saida": Item("Mês de saída em qualquer ano (1–12)", "month(i.DT_SAIDA)", kind="mes_civil"),
    "raca_identificada": Item("Preenchimento de raça/cor (sim/não)", "coalesce(rc.RACA_COR BETWEEN 1 AND 5, false)", ("raca",), "booleano"),
    "categoria_cid": Item("Categoria do CID principal (uma letra e dois dígitos)", "upper(left(i.DIAG_PRINC, 3))", kind="categoria_cid"),
    "diagnostico_nome": Item("Nome do diagnóstico principal para resolução no dicionário", "i.DIAG_PRINC", kind="nome_cid"),
    "idade": number("Idade registrada em anos completos no SIHRD9", "i.IDADE"),
    "faixa_idade": Item("Faixas contíguas de idade definidas por cortes_idade", "i.IDADE"),
    "uti": Item("Internação com utilização de UTI", "(i.MARCA_UTI > 0)", kind="booleano"),
    "tipo_uti": Item("Tipo registrado de UTI, conforme o cadastro da marca de UTI", "mu.DESCRICAO", ("marca_uti",)),
    "hospital_sem_obito_na_base": Item("Estabelecimento sem qualquer óbito em todas as suas AIHs no arquivo",
                                      "(i.CNES IS NOT NULL AND i.CNES NOT IN (SELECT CNES FROM internacao WHERE CNES IS NOT NULL AND MORTE))",
                                      kind="booleano"),
    "hospital_sem_uti_na_base": Item("Estabelecimento sem qualquer uso de UTI em todas as suas AIHs no arquivo",
                                    "(i.CNES IS NOT NULL AND i.CNES NOT IN (SELECT CNES FROM internacao WHERE CNES IS NOT NULL AND MARCA_UTI > 0))",
                                    kind="booleano"),
    "fim_de_semana_entrada": Item("Entrada no sábado ou domingo", "(dayofweek(i.DT_INTER) IN (0, 6))", kind="booleano"),
    "diagnostico_secundario_informado": Item("Há CID secundário registrado nos campos de qualquer período", HAS_SECONDARY, kind="booleano"),
    "valor_informado": Item("Valor total da AIH informado", "(i.VAL_TOT IS NOT NULL)", kind="booleano", presence_of="i.VAL_TOT"),
    "servico_hospitalar_informado": Item("Valor de serviços hospitalares (VAL_SH) informado", "(i.VAL_SH IS NOT NULL)", kind="booleano", presence_of="i.VAL_SH"),
    "codigo_leito": number("Código da especialidade do leito na AIH", "i.ESPEC"),
    "complexidade": Item("Complexidade assistencial", "cx.DESCRICAO", ("complexidade",)),
    "contraceptivo": Item("Método contraceptivo registrado em CONTRACEP1", "ct.DESCRICAO", ("contraceptivo",)),
    "vinculo_previdenciario": Item("Vínculo previdenciário informado no dicionário", "vp.DESCRICAO", ("vinculo",)),
    "regiao_saude_res": Item("Região de saúde de residência", "mr.NO_REGIAO_SAUDE", ("res",)),
    "diarias_acompanhante": number("Diárias de acompanhante por AIH", "i.DIAR_ACOM"),
    "cid_secundario": Item("CID secundário informado no campo DIAG_SECUN (sem marcadores vazios)", "CASE WHEN trim(i.DIAG_SECUN) NOT IN ('', '0', '0000') THEN trim(i.DIAG_SECUN) END"),
    "codigo_hosp": number("Código do município do hospital (6 dígitos)", "h.MUNIC_MOV", "hospital"),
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
    "especialidade": Item("Especialidade do leito da AIH", BED_LABEL),
    "cid_principal": Item("CID principal (código)", "i.DIAG_PRINC",
                          presence_of="CASE WHEN trim(i.DIAG_PRINC) NOT IN ('', '0', '0000') THEN i.DIAG_PRINC END"),
    "capitulo_cid": Item("Capítulo do diagnóstico principal", "cd.DS_CAPITULO", ("cid",)),
    "obito_registrado": Item("Óbito na AIH", "i.MORTE", kind="booleano"),
}
# Fields carry individual AIH amounts; filters run before aggregation.
MONEY_COMPONENTS = (
    ("valor_aih", "VAL_TOT", "valor total da AIH", "valor_medio"),
    ("valor_servico_hospitalar", "VAL_SH", "valor de serviços hospitalares", "servico_hospitalar_medio"),
    ("valor_servico_profissional", "VAL_SP", "valor de serviços profissionais", "profissional_medio"),
    ("valor_uti", "VAL_UTI", "valor faturado de UTI", "uti_valor_medio"),
)
for field, column, label, mean_key in MONEY_COMPONENTS:
    expr = f"i.{column}"
    ADMISSION_FIELDS[field] = Item(f"{label.capitalize()} por AIH (R$; {column})", expr, kind="moeda")
    METRICS[AIH].setdefault(mean_key, measure(f"Média do {label} por AIH com valor informado (R$)", f"avg({expr})", expr))
    charged = f"CASE WHEN {expr} > 0 THEN {expr} END"
    METRICS[AIH][mean_key + "_positivo"] = measure(
        f"Média do {label} nas AIHs com cobrança positiva (R$)", f"avg({charged})", charged)

FIELDS = {
    AIH: ADMISSION_FIELDS,
    PROC: {
        **{k: replace(v, joins=("admissao", *v.joins)) for k, v in ADMISSION_FIELDS.items()},
        "aih": Item("Chave de AIH para contar grupos de registros (uso agregado)", "p.N_AIH", kind="inteiro"),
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
# Expose individual municipality-year values for filters, alongside the aggregate measures.
for key, item in METRICS[SOC].items():
    if item.sql.startswith("sum(") and item.observed:
        FIELDS[SOC][key + "_municipal"] = number(item.label + " no município-ano", item.observed)
METRICS[SOC]["municipios_distintos"] = measure("Municípios distintos com registro", "count(distinct s.CO_MUNICIPIO_6D)")
# Each entry is a separate reference population. Counts never join admissions.
REGISTRIES = {
    "cad_tipo_uti": ("marca_uti", "marcas de utilização de UTI", "MARCA_UTI"),
    "cad_especialidade": ("especialidade", "especialidades do CNES", "ESPEC"),
    "cad_nacionalidade": ("nacionalidade", "nacionalidades", "NACIONAL"),
    "cad_raca": ("raca_cor", "categorias de raça/cor", "RACA_COR"),
    "cad_vinculo": ("vincprev", "tipos de vínculo previdenciário", "VINCPREV"),
    "cad_instrucao": ("instrucao", "níveis de instrução", "INSTRU"),
    "cad_municipio": ("municipios", "municípios", "CO_MUNICIPIO_6D"),
    "cad_hospital": ("hospital", "estabelecimentos hospitalares", "CNES"),
    "cad_cid": ("cid", "códigos CID", "CID"),
}
for source, (table, label, code) in REGISTRIES.items():
    BASE[source] = f"{table} d"
    GRAIN[source] = f"registros do cadastro de {label}"
    FIELDS[source] = {"codigo": Item("Código cadastral", f"cast(d.{code} as varchar)")}
    METRICS[source] = {"cadastrados": measure(f"Total no cadastro de {label}", "count(*)"),
                       "codigos_cadastrais_distintos": measure(f"Códigos distintos de {label} no cadastro", f"count(distinct d.{code})")}
    if source == "cad_cid":
        FIELDS[source]["codigo"] = Item("Código CID cadastral", "d.CID", kind="codigo_cid")
    if source not in {"cad_municipio", "cad_hospital"}:
        FIELDS[source]["descricao"] = Item("Descrição cadastral", "d.DESCRICAO")
        METRICS[source]["descricao_cadastral"] = measure("Descrição cadastrada", "min(d.DESCRICAO)")
FIELDS["cad_municipio"].update(regiao_saude=Item("Região de saúde", "nullif(trim(d.NO_REGIAO_SAUDE), '')"), municipio=Item("Município", "d.NO_MUNICIPIO"), uf=Item("UF", "d.SG_UF"))
FIELDS["cad_hospital"].update(gestao=Item("Código de gestão do estabelecimento", "d.GESTAO"),
                             natureza=Item("Código de natureza do estabelecimento", "d.NATUREZA"), municipio=Item("Município do estabelecimento", "mc.NO_MUNICIPIO", ("municipio_cadastro",)),
                             uf=Item("UF do estabelecimento", "mc.SG_UF", ("municipio_cadastro",)))
METRICS["cad_municipio"].update(
    regioes_distintas=measure("Regiões de saúde distintas com nome informado", "count(distinct nullif(trim(d.NO_REGIAO_SAUDE), ''))"),
    ufs_distintas=measure("UFs distintas no cadastro municipal", "count(distinct d.SG_UF)"),
    latitude=measure("Latitude (graus)", "min(d.latitude)"),
    longitude=measure("Longitude (graus)", "min(d.longitude)"),
)
LOOKUP_KEYS = {"descricao_cadastral": {"codigo"}, "latitude": {"codigo", "municipio"}, "longitude": {"codigo", "municipio"}}

JOINS = {
    "admissao": "LEFT JOIN internacao i ON i.N_AIH = p.N_AIH",
    "marca_uti": "LEFT JOIN marca_uti mu ON mu.MARCA_UTI = i.MARCA_UTI",
    "res": "LEFT JOIN municipios mr ON mr.CO_MUNICIPIO_6D = CASE WHEN i.MUNIC_RES BETWEEN 530000 AND 539999 THEN 530010 ELSE i.MUNIC_RES END",
    "hospital": "LEFT JOIN hospital h ON h.CNES = i.CNES",
    "local": "LEFT JOIN municipios mh ON mh.CO_MUNICIPIO_6D = CASE WHEN h.MUNIC_MOV BETWEEN 530000 AND 539999 THEN 530010 ELSE h.MUNIC_MOV END",
    "sexo": "LEFT JOIN sexo sx ON sx.SEXO = i.SEXO",
    "raca": "LEFT JOIN raca_cor rc ON rc.RACA_COR = i.RACA_COR",
    "carater": "LEFT JOIN car_int ci ON ci.CAR_INT = i.CAR_INT",
    "complexidade": "LEFT JOIN complexidade cx ON cx.COMPLEX = i.COMPLEX",
    "contraceptivo": "LEFT JOIN contraceptivos ct ON ct.CONTRACEPTIVO = i.CONTRACEP1",
    "vinculo": "LEFT JOIN vincprev vp ON vp.VINCPREV = i.VINCPREV",
    "cid": "LEFT JOIN cid cd ON cd.CID = i.DIAG_PRINC",
    "procedimento": "LEFT JOIN procedimentos pr ON pr.PROC_REA = p.PROC_REA",
    "municipio": "LEFT JOIN municipios ms ON ms.CO_MUNICIPIO_6D = s.CO_MUNICIPIO_6D",
    "municipio_cadastro": "LEFT JOIN municipios mc ON mc.CO_MUNICIPIO_6D = CASE WHEN d.MUNIC_MOV BETWEEN 530000 AND 539999 THEN 530010 ELSE d.MUNIC_MOV END",
}

SUPPLEMENTARY_JOINS = {
    "cid_manuais": ("cid", "LEFT JOIN (SELECT CID, DS_CAPITULO FROM cid UNION ALL "
                    "SELECT m.CID, m.DS_CAPITULO FROM cid_manuais m ANTI JOIN cid USING (CID)) cd ON cd.CID = i.DIAG_PRINC"),
    "procedimentos_manuais": ("procedimento", "LEFT JOIN (SELECT PROC_REA, NOME_PROC FROM procedimentos UNION ALL "
                              "SELECT m.PROC_REA, m.NOME_PROC FROM procedimentos_manuais m ANTI JOIN procedimentos USING (PROC_REA)) pr ON pr.PROC_REA = p.PROC_REA"),
}


def vocabulary():
    def describe(items):
        return ", ".join(f"{k}={v.label}" for k, v in items.items())

    return "\n".join([
        *(f"{k} mede {describe(v)}." for k, v in METRICS.items()),
        f"internacoes agrupa/filtra por {describe(ADMISSION_FIELDS)}.",
        "procedimentos aceita os mesmos campos e codigo_proc, procedimento.",
        *(f"{k} agrupa/filtra por {describe(FIELDS[k])}." for k in REGISTRIES),
        f"indicadores agrupa/filtra por {describe(FIELDS[SOC])}.",
    ])
