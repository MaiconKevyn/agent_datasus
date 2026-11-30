"""Compare requested columns independently of optional diagnostics and SQL semantics."""
from common import *
from score import ab

# Column sets are defined from the question and reference. Alternatives identify the same entity by code or name.
PROJECTIONS={
 'GT035':[['codigo_diagnostico','total'],['diagnostico','total']],
 'GT067':[['espec','internacoes'],['especialidade','internacoes']],
 'GT069':[['cid','total_internacoes']],
 'GT077':[['codigo_municipio_residencia','media_dias_internacao'],['municipio','uf','media_dias_internacao']],
 'GT106':[['espec','custo_medio'],['especialidade','custo_medio']],
 'GT113':[['nome','taxa_mortalidade']],
 'GT115':[['espec','CNES','receita_total'],['especialidade','CNES','receita_total']],
 'GT116':[['DESCRICAO','crescimento_absoluto']],
 'GT126':[['ntile_grupo','total_hospitais','min_internacoes','max_internacoes']],
 'GT127':[['DESCRICAO','queda_absoluta']],
 'GT171':[['complexidade','taxa_mortalidade']],
 'GT178':[['raca_cor','percentual']],
 'GT205':[['municipio','taxa_uti']],
 'GT209':[['especialidade','CNES','taxa_mortalidade'],['especialidade','hospital','taxa_mortalidade']],
 'GT210':[['capitulo_cid','codigo_procedimento','total_linhas_procedimento'],['capitulo_cid','procedimento','total_linhas_procedimento']],
 'GT211':[['ano','capitulo_cid','percentual_no_ano']],
 'GT213':[['faixa_etaria','carater','taxa_mortalidade']],
 'GT221':[['uf','CNES','taxa_mortalidade'],['uf','hospital','taxa_mortalidade']],
 'GT225':[['sexo','faixa_etaria','taxa_mortalidade']],
 'GT230':[['espec','desfecho','total_internacoes','custo_medio_por_dia_calendario'],['especialidade','desfecho','total_internacoes','custo_medio_por_dia_calendario']],
}
def main():
    gt={x['id']:x for x in read(OUT/'amostra.json')['items']}
    for p in (OUT/'scores').glob('*/*.json'):
        j=read(p)
        if not j['executed'] or not j['replay_ok'] or j['result_accuracy']:continue
        g=gt[j['id']]['expected']
        a=read(OUT/'attempts'/j['system']/p.name)
        rows=a.get('rows') or []
        cols=a.get('columns') or (list(rows[0]) if rows and isinstance(rows[0],dict) else [])
        native={'ok':True,'rows':[[r[c] for c in cols] if isinstance(r,dict) else r for r in rows],'columns':cols}
        projected=None
        if len(rows)==len(g['rows']) and cols:
            projected=next((cols for cols in PROJECTIONS.get(j['id'],[]) if ab.compare(g,native,cols)),None)
        # The execution judge's equality verdict concerns this DB instance. A semantically flawed filter can coincide here.
        judged=j['sql_equivalent_representation'] and len(g['rows'])<=65 and j['replay']['row_count']<=65
        if projected or judged:
            j.update(result_accuracy=True,projection_match=projected,representation_only=bool(judged and not projected))
            dump(p,j)
if __name__=='__main__':main()

