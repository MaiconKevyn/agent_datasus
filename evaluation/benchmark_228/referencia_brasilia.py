"""Curadoria da referência municipal do SIH. Usada somente no benchmark."""
from common import connection, execute

TABNET = "https://tabnet.datasus.gov.br/cgi/territorio/DF_municip.cnv"
DEFINICAO = "https://tabnet.datasus.gov.br/cgi/sih/cnv/nrdf.def"
SQL_MUNICIPIOS = """SELECT m.SG_UF AS uf, m.NO_MUNICIPIO AS municipio, COUNT(*) AS total_internacoes
FROM internacao i
JOIN municipios m ON m.CO_MUNICIPIO_6D =
    CASE WHEN i.MUNIC_RES BETWEEN 530000 AND 539999 THEN 530010 ELSE i.MUNIC_RES END
GROUP BY m.CO_MUNICIPIO_6D, m.SG_UF, m.NO_MUNICIPIO
ORDER BY total_internacoes DESC, m.CO_MUNICIPIO_6D
LIMIT 10"""
JUSTIFICATIVA = ("A definição nrdf.def do SIH aplica DF_municip.cnv a MUNIC_RES. "
                 "A conversão municipal de Brasília inclui 530010, 530000–530009 e 530011–539999. "
                 "O corte em 530099 excluía parte dos residentes do DF.")

def corrigir_referencia(items):
    row = next(x for x in items if x["id"] == "GT051")
    if row["sql"] == SQL_MUNICIPIOS and row.get("fonte_territorial") == TABNET:
        return
    with connection() as conn:
        result = execute(conn, SQL_MUNICIPIOS)
    if not result["ok"] or result["truncated"]:
        raise RuntimeError(f"Falha ao recalcular a referência municipal: {result}")
    row.update(sql=SQL_MUNICIPIOS, expected=result, status="Corrected",
               manual_reason=JUSTIFICATIVA, fonte_territorial=TABNET,
               confirmation={"ok": True, "reason": JUSTIFICATIVA, "sources": [DEFINICAO, TABNET]})
