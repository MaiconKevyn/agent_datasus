"""Rebuild the aggregate data profile and schema inventory without retrieving patient-level data."""
import json
from pathlib import Path
import duckdb

from datasus.config import Settings

QUERIES = {
    "inventario": """select table_name, column_name, data_type from information_schema.columns
        where table_schema='main' order by table_name, ordinal_position""",
    "esquemas": "select table_schema, table_type, count(*) as objetos from information_schema.tables group by all order by 1,2",
    "chaves": """select table_name, constraint_column_names from duckdb_constraints()
        where schema_name='main' and constraint_type='PRIMARY KEY' order by 1""",
    "datas": """select min(dt_inter) entrada_min, max(dt_inter) entrada_max,
        min(dt_saida) saida_min, max(dt_saida) saida_max, count(*) aihs,
        count(*)-count(dt_inter) sem_entrada, count(*)-count(dt_saida) sem_saida,
        count(*)-count(dias_perm) sem_dias, count(*)-count(morte) sem_desfecho,
        count(*)-count(val_tot) sem_valor, min(dias_perm) dias_min, max(dias_perm) dias_max,
        count(*) filter(where diag_secun='') cid_secundario_vazio from internacao""",
    "admissoes": "select year(dt_inter) ano, count(*) aihs from internacao group by 1 order by 1",
    "procedimentos": """select count(*) vinculos,count(distinct n_aih) aihs,
        count(*)-count(proc_rea) sem_codigo from internacao_procedimento""",
    "sem_aih": "select count(*) total from internacao_procedimento anti join internacao using(n_aih)",
    "sem_descricao_procedimento": "select count(*) total from internacao_procedimento anti join procedimentos using(proc_rea)",
    "sem_hospital": "select count(*) total from internacao anti join hospital using(cnes)",
    "sem_municipio_hospital": "select count(*) hospitais from hospital anti join municipios on munic_mov=co_municipio_6d",
    "sem_cid_principal": "select count(*) total from internacao anti join cid on diag_princ=cid.cid",
    "residencia": """select m.sg_uf uf,count(*) aihs from internacao i left join municipios m
        on m.co_municipio_6d=i.munic_res group by 1 order by 1""",
    "raca_cor": """select i.raca_cor codigo, r.descricao,count(*) aihs from internacao i
        left join raca_cor r using(raca_cor) group by 1,2 order by 1""",
    "sexo": """select s.sexo codigo,s.descricao,coalesce(sum(i.n_aih),0) aihs from sexo s
        left join (select sexo, count(*) n_aih from internacao group by sexo) i using(sexo)
        group by 1,2 order by 1""",
    "unidades_idade": "select distinct cod_idade from internacao order by 1",
    "indicadores": """select nu_ano ano,count(*) registros,count(qt_leitos_sus) com_leitos,
        count(qt_populacao) com_populacao from socioeconomico group by 1 order by 1""",
}

if __name__ == "__main__":
    profile = {}
    with duckdb.connect(str(Settings.load().database), read_only=True) as db:
        for key, sql in QUERIES.items():
            cursor = db.execute(sql)
            profile[key] = {"sql": sql, "colunas": [c[0] for c in cursor.description], "linhas": cursor.fetchall()}
    out = Path(__file__).resolve().parents[1] / "docs" / "perfil.json"
    out.write_text(json.dumps(profile, ensure_ascii=False, indent=2, default=str) + "\n")
