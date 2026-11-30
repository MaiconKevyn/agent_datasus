"""Independent semantic check, final scope adjustments and seeded stratified sampling."""
import argparse
import hashlib
import math
import random
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from common import *
from referencia_brasilia import corrigir_referencia

CHECK="""Audite se pergunta final e SQL são adequados à pergunta original no SIHRD9. Prove ou refute a equivalência semântica, examine a unidade de análise, duplicação nos joins, denominadores, períodos, perdas de cobertura e filtros não pedidos. O diagnóstico principal NÃO é causa do óbito; o código real de causa CID_MORTE tem cobertura parcial histórica. MARCA_UTI indica uso; VAL_UTI indica faturamento; são diferentes. Internações não identificam pessoas únicas. A coluna IDADE neste arquivo foi normalizada em anos (medianas por COD_IDADE 2,3,4,5 são 0,0,39,102). Exame registrado não informa positividade. Para contagens cadastrais aceite escopo definido pela pergunta. Aceite esclarecimento de interpretação razoável, sem substituir a variável clínica. Se a pergunta e o SQL são consistentes, responda JSON {ok:true,reason:justificativa específica}. Reprove se problema material ou incerteza substancial; inclua classificação Invalid, Ambiguous ou Unverifiable no campo status e razão. Não exija detalhes cosméticos nem colunas extras não pedidas. Avalie os identificadores de schema fornecidos. Não altere SQL nem responda à pergunta."""
OVERRIDES={
 'GT002':('Quantos óbitos foram registrados entre as internações da base?',None,'Corrigida sigla digitada na revisão.'),
 'GT003':('Quantos procedimentos diferentes constam na tabela principal de procedimentos cadastrados?',None,'Delimitado o cadastro principal. A chave PROC_REA é única nesse cadastro.'),
 'GT004':('Quantos códigos CID-10 constam na tabela principal do cadastro CID?',None,'Separado cadastro principal de códigos manuais complementares.'),
 'GT030':('Quantas internações de pacientes do sexo feminino foram registradas?', 'SELECT COUNT(*) AS internacoes_femininas FROM internacao WHERE SEXO IN (2,3)','Contar AIHs femininas; não há identificador para deduplicar mulheres.'),
 'GT039':('Quais são as três causas de óbito registradas mais frequentes entre as internações de mulheres com causa de óbito informada?', 'SELECT i.CID_MORTE AS cid, coalesce(c.DESCRICAO,m.DESCRICAO) AS causa, count(*) AS total FROM internacao i LEFT JOIN cid c ON i.CID_MORTE=c.CID LEFT JOIN cid_manuais m ON i.CID_MORTE=m.CID WHERE i.MORTE AND i.SEXO IN (2,3) AND i.CID_MORTE NOT IN (\'\',\'0\',\'0000\') GROUP BY 1,2 ORDER BY total DESC,cid LIMIT 3','Usada a causa registrada no CID_MORTE, cuja cobertura é parcial.'),
 'GT048':('Quais são as dez causas de óbito registradas mais frequentes, com descrição, entre as internações com causa informada?', 'SELECT i.CID_MORTE AS cid, coalesce(c.DESCRICAO,m.DESCRICAO) AS causa, count(*) AS total FROM internacao i LEFT JOIN cid c ON i.CID_MORTE=c.CID LEFT JOIN cid_manuais m ON i.CID_MORTE=m.CID WHERE i.MORTE AND i.CID_MORTE NOT IN (\'\',\'0\',\'0000\') GROUP BY 1,2 ORDER BY total DESC,cid LIMIT 10','Limitado aos óbitos com causa registrada.'),
 'GT041':('Quantos estabelecimentos hospitalares distintos atenderam internações com uso de UTI e entrada em 2020?', 'SELECT count(distinct CNES) FROM internacao WHERE MARCA_UTI > 0 AND year(DT_INTER)=2020','Uso de UTI é identificado pela marca, independentemente da cobrança.'),
 'GT099':('Qual foi o valor total faturado pelas internações que utilizaram UTI, considerando todo o valor da internação?', 'SELECT sum(VAL_TOT) FROM internacao WHERE MARCA_UTI>0','A pergunta pede o gasto das internações com UTI, incluindo todos os componentes.'),
}
def process(x):
    folder=OUT/'confirmations';folder.mkdir(exist_ok=True)
    path=folder/(x['id']+'.json')
    if path.exists() and (not x.get('resource_retry') or read(path).get('resource_retry')):return read(path)
    if x['id'] in OVERRIDES:
        q,sql,why=OVERRIDES[x['id']]
        x.update(question=q,status='Corrected',manual_reason=why)
        if sql:
            with connection() as con:x.update(sql=sql,expected=execute(con,sql))
    if x['status'] in ('Valid','Corrected'):
        if not x['expected']['ok'] or x['expected'].get('truncated'):
            x['status']='Unverifiable'
        else:
            s=(PROJECTS/'text-to-sql-chatbot/knowledge/sihrd9.yaml').read_text().split('# EXEMPLOS')[0]
            chk=assess(CHECK+'\n'+s,dict(original=x['original']['question'],question=x['question'],sql=x['sql'],
                columns=x['expected']['columns'],rows=x['expected']['rows'][:5],row_count=len(x['expected']['rows'])))
            if type(chk.get('ok'))!=bool:raise ValueError('Invalid confirmation')
            x['confirmation']=chk
            if not chk['ok']:x['status']=chk.get('status') if chk.get('status') in ('Invalid','Ambiguous','Unverifiable') else 'Unverifiable'
    dump(path,x)
    return x

def freeze(items):
    corrigir_referencia(items)
    schema=(PROJECTS/'text-to-sql-chatbot/knowledge/sihrd9.yaml').read_text()
    for x in items:
        if x['status']=='Valid' and (x['question']!=x['original']['question'] or x['sql'].strip().rstrip(';')!=x['original']['query'].strip().rstrip(';')):
            x['status']='Corrected'
        note=x['original'].get('notes','')
        historical=re.search(r'(?i)result:\s*(.+)',note)
        x['historical_expectation']=historical.group(1) if historical else None
        if historical:
            x['observed_reference_preview']={'rows':x['expected'].get('rows',[])[:3], 'row_count':len(x['expected'].get('rows',[]))}
    examples={q.casefold() for q in re.findall(r'- question: "([^"]+)"',schema)}
    for x in items:
        if x['status'] not in ('Valid','Corrected'):continue
        reason=None
        if x['id'] in ('GT046','GT052'):reason='Duplicata de outro item.'
        if x['question'].casefold() in examples or x['original']['question'].casefold() in examples:
            reason='Correspondência com exemplo de prompt.'
        rows=x['expected']['rows']
        if len(rows)==1 and len(rows[0])==1 and type(rows[0][0])==int and abs(rows[0][0])>=1000:
            value=rows[0][0]
            if any(v in schema for v in [str(value),f'{value:,}'.replace(',','.')]):
                reason='Valor escalar já exposto no catálogo disponibilizado ao modelo.'
        x['sampling_exclusion']=reason
    dump(OUT/'ground_truth_revisado.json',items)
    good=[x for x in items if x['status'] in ('Valid','Corrected') and not x.get('sampling_exclusion')]
    groups=defaultdict(list)
    for x in good:groups[x['difficulty'],x['category']].append(x)
    n=min(100,len(good))
    quotas={k:n*len(v)/len(good) for k,v in groups.items()}
    counts={k:math.floor(v) for k,v in quotas.items()}
    for k in sorted(groups,key=lambda k:(counts[k]-quotas[k],k))[:n-sum(counts.values())]:counts[k]+=1
    rng=random.Random(42)
    sample=[x for k in sorted(groups) for x in rng.sample(groups[k],counts[k])]
    rng.shuffle(sample)
    dump(OUT/'amostra.json',dict(seed=42,source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
         eligible=len(good),items=[{k:x[k] for k in ('id','question','sql','expected','category','difficulty')} for x in sample]))

def recover_resources(items):
    import tempfile
    from validate import REVIEW
    schema=(PROJECTS/'text-to-sql-chatbot/knowledge/sihrd9.yaml').read_text().split('# EXEMPLOS')[0]
    for x in items:
        error=x['expected'].get('error','').casefold()
        if not any(s in error for s in ('out of memory','interrupt','out of disk','temp_directory')):continue
        with tempfile.TemporaryDirectory() as folder, duckdb.connect(str(DB),read_only=True,config={
            'threads':4,'memory_limit':'12GB','max_temp_directory_size':'12GB','enable_external_access':'false','temp_directory':folder}) as c:
            retry=execute(c,x['sql'])
            x['resource_retry']={'initial_error':error,'successful':retry['ok']}
            if not retry['ok']:continue
            review=assess(REVIEW+'\n'+schema,dict(original=x['original'],candidate={'question':x['question'],'sql':x['sql']},
                execution={**retry,'rows':retry['rows'][:5]}))
            q=review.get('question') or x['question'];sql=review.get('sql') or x['sql']
            if sql!=x['sql']:retry=execute(c,sql)
            x.update(question=q,sql=sql,expected=retry,review=review,status=review['status'] if retry['ok'] and not retry['truncated'] else 'Unverifiable')
    return items

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--partial',action='store_true');args=ap.parse_args()
    files=sorted((OUT/'reviews').glob('*.json'))
    items=[read(p) for p in files]
    if not args.partial:items=recover_resources(items)
    with ThreadPoolExecutor(8) as pool:items=list(pool.map(process,items))
    if not args.partial:
        assert {x['id'] for x in items}=={x['id'] for x in read(SOURCE)}
        freeze(items)

if __name__=='__main__':main()

