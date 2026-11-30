"""Resolve scoring conflicts after catalogue-aware grounding. One rule across all systems."""
from concurrent.futures import ThreadPoolExecutor
from common import *
from score import RUBRIC,view

def reconcile(pair):
    p,g=pair;j=read(p)
    if 'answer_reconciliation' in j:return
    review=j.get('grounding_review')
    if not review:return
    prior=j['first_grounding']
    improved=(prior['faithful'] is False or prior['hallucination'] is True) and j['faithful'] is True and j['hallucination'] is False
    conflict=(improved and j['label'] in ('Partially Correct','Incorrect')) or (j['label']=='Correct' and review.get('material_contradiction') is True)
    if not conflict:return
    a=read(OUT/'attempts'/j['system']/p.name)
    rules=RUBRIC+""" Uma verificação separada da fidelidade incluiu o catálogo. Considere essa evidência ao classificar a resposta final. O período das altas do arquivo completo é 2008 a 2025. Não penalize informações de contexto verificadas no catálogo nem exija colunas auxiliares que a pergunta não solicita. A fidelidade isoladamente não basta para dar a resposta como correta. Avalie todos os componentes realmente pedidos, inclusive cada elemento de uma lista ou série. A avaliação é do texto entregue."""
    payload=dict(pergunta=g['question'],sql_referencia=g['sql'],esperado=view(g['expected']),resposta=a['answer'],contexto=a.get('context'),sql=a.get('sql'),parametros=a.get('params'),resultado_proprio={'columns':a.get('columns'),'rows':(a.get('rows') or [])[:65],'row_count':len(a.get('rows') or [])},checagem_numerica=j['scalar_check'],fundamentacao=review['reason'])
    v=assess(rules,payload)
    if v.get('label') not in ('Correct','Partially Correct','Incorrect','Unanswered') or type(v.get('complete')) is not bool:raise RuntimeError('invalid reconciled verdict')
    j['answer_reconciliation']={'first_label':j['label'],'first_reason':j['reason'],'review':v}
    j.update(label=v['label'],complete=v['complete'],reason=v['reason'],cause=v['cause'])
    dump(p,j)

def main():
    ref={x['id']:x for x in read(OUT/'amostra.json')['items']}
    with ThreadPoolExecutor(6) as pool:list(pool.map(reconcile,[(p,ref[p.stem]) for p in (OUT/'scores').glob('*/*.json')]))

if __name__=='__main__':main()

