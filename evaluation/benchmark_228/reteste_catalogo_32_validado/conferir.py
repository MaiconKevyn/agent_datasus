"""Compara por ID os pareceres completos e confere os valores publicados nas oito questões."""
import csv
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent
base = root.parent/'comparativo_32'
targets = {'GT029','GT061','GT104','GT119','GT138','GT155','GT173','GT200'}


def read(p):
    return json.loads(p.read_text())


def artifact(folder,stage,key):
    return read(folder/stage/'agent_datasus'/(key+'.json'))


def fmt(value):
    return (f'{value:,}' if isinstance(value,int) else f'{value:,.2f}').translate(str.maketrans('.,',',.'))


def audit(key,a,g):
    rows = g['expected']['rows']
    lines = a['answer'].splitlines()
    actual = [dict(zip(a['columns'],row)) for row in a.get('rows') or []]
    if not actual:
        return False
    if key in {'GT029','GT104','GT138','GT155'}:
        target=rows[0][0]
        return len(actual)==1 and any(isinstance(v,(int,float)) and abs(v-target)<0.005 for v in actual[0].values()) and fmt(target) in a['answer']
    if key=='GT119':
        measures=[k for k in a['columns'] if 'uti' in k and 'medio' in k]
        positive=next((k for k in measures if k.endswith('_positivo')),None)
        metric=positive or next(iter(measures),None)
        if metric is None or 'especialidade' not in a['columns'] or 'sexo' not in a['columns']:
            return False
        projected=[(r['especialidade'],r['sexo'],round(r[metric],2)) for r in actual if r[metric] is not None]
        expected=[(specialty,sex,value) for _,specialty,sex,value in rows]
        return Counter(projected)==Counter(expected) and all(any(name in line and sex in line and fmt(val) in line for line in lines) for name,sex,val in expected)
    if key=='GT061':
        expected=[tuple(row) for row in rows]
        return Counter((r.get('idade'),r.get('aihs')) for r in actual)==Counter(expected) and all(f'{age}\t{fmt(n)}' in lines for age,n in expected)
    if key=='GT173':
        expected=[(code,n) for code,_,n in rows]
        return [(r.get('cid_principal'),r.get('aihs')) for r in actual]==expected and all(any(code in line and fmt(n) in line for line in lines) for code,n in expected)
    if key=='GT200':
        expected=[tuple(row) for row in rows]
        return Counter((r.get('tipo_uti'),r.get('aihs')) for r in actual)==Counter(expected) and all(any(name in line and fmt(n) in line for line in lines) for name,n in expected)
    raise KeyError(key)


def main():
    sample=root/'amostra.json'
    assert sample.read_bytes()==(base/'amostra.json').read_bytes()
    items=read(sample)['items']
    keys={g['id'] for g in items}
    assert len(keys)==len(items)==32
    for d in (base,root):
        for stage in ('scores','attempts'):
            assert {f.stem for f in (d/stage/'agent_datasus').glob('*.json')}==keys
    records=[]
    for g in items:
        k=g['id']
        a=artifact(root,'attempts',k)
        s=artifact(root,'scores',k)
        old=artifact(base,'scores',k)['label']
        assert g['question']==a['question']==artifact(base,'attempts',k)['question']
        assert all(c['model']=='gpt-6-luna' and (c.get('http')!=200 or c.get('served_model')==c['model']) for c in a['calls'] or [])
        records.append(dict(id=k, pergunta=g['question'],grupo='oito alvos' if k in targets else '20 acertos' if old=='Correct' else 'demais quatro',antes=old,depois=s['label'],resultado_sql=s['result_accuracy'],semantica_sql=s['sql_semantic'],valores_e_texto=audit(k,a,g) if k in targets else '',motivo=s['reason']))
    with (root/'comparacao_32.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0].keys()); w.writeheader(); w.writerows(records)
    previous=[r for r in records if r['antes']=='Correct']
    assert len(previous)==20 and all(r['id'] not in targets for r in previous)
    targets_rows=[r for r in records if r['id'] in targets]
    summary=dict(placar=Counter(r['depois'] for r in records),
                 recuperadas=[r['id'] for r in targets_rows if r['depois']=='Correct'],
                 valores_e_texto_conferem=[r['id'] for r in targets_rows if r['valores_e_texto']],
                 preservados=sum(r['depois']=='Correct' for r in previous),
                 regressoes=[r['id'] for r in previous if r['depois']!='Correct'],
                 corretas_sql_texto=sum(r['depois']=='Correct' and r['resultado_sql'] and r['semantica_sql'] for r in records),
                 remanescentes=[r['id'] for r in records if r['depois']!='Correct'],
                 controles={k:v['confere'] for k,v in read(root/'controles/verificacao.json').items()})
    hospital = artifact(root,'attempts','GT024')
    expected = next(g for g in items if g['id']=='GT024')['expected']['rows']
    reference = Counter((code,n) for code,n in expected)
    structured = Counter((r[hospital['columns'].index('cnes')],r[hospital['columns'].index('aihs')]) for r in hospital['rows'])
    lines = hospital['answer'].splitlines()
    table = list(csv.reader(lines[1:-1], delimiter='\t'))
    text_pairs = Counter((r[1],int(r[2].replace('.',''))) for r in table if len(r)==3)
    confirmed = (len(table)==len(reference) and text_pairs==structured==reference
                 and lines[-1]==f'Total de grupos apresentados: {fmt(len(reference))}.')
    summary['conferencia_GT024'] = dict(pares_esperados=len(reference), linhas_textuais=len(table),
                                       rodape=lines[-1], resultado_e_texto_integrais=confirmed)
    summary['preservados_apos_conferencia'] = summary['preservados'] + int(confirmed and 'GT024' in summary['regressoes'])
    summary['corretas_apos_conferencia'] = summary['placar'].get('Correct',0) + int(confirmed and 'GT024' in summary['regressoes'])
    (root/'resumo.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    main()
