from collections import Counter
from common import *

def main():
    items=read(OUT/'ground_truth_revisado.json')
    sample=read(OUT/'amostra.json')
    counts=Counter(x['status'] for x in items)
    raw_ok=sum(x['original_execution']['ok'] for x in items)
    rows=['# Validação do ground truth SIH-RD','',
        f'Dos {len(items)} itens originais, {raw_ok} tiveram SQL executável sem adaptação no arquivo SIHRD9. A aprovação para sorteio exigiu que a consulta final executasse e que a pergunta e o resultado fossem semanticamente compatíveis.','',
        f'A base contém 211.824.495 AIHs. O arquivo original não possui resultados estruturados por item. Há expectativas nas notas, algumas históricas. Os valores de referência da versão revisada são as linhas efetivamente obtidas nesta execução.','',
        '| Classificação | Itens |','|---|---:|',*[f'| {k} | {counts[k]} |' for k in ['Valid','Corrected','Ambiguous','Invalid','Unverifiable']],'',
        f'Após as exclusões de amostragem, {sample["eligible"]} itens ficaram elegíveis e {len(sample["items"])} foram sorteados. A amostra usa seed 42, estratos conjuntos de dificuldade original e categoria, e alocação proporcional pelos maiores restos. Estratos raros podem ter zero representantes.','',
        'Cada item preserva os campos originais, a execução inicial, a referência candidata, a decisão de revisão, a confirmação quando aplicável e a execução final. Uma execução bem-sucedida em um item excluído documenta o que o SQL calculou. As fontes candidatas foram a migração local gt_sihrd9.jsonl e o SQL original. Duas verificações semânticas com gpt-6-luna examinaram os itens aprovados. As consultas novas passaram por reexecução. Os perfis do banco aferiram cardinalidade, desfechos, marcadores de UTI, procedimentos e unidades de idade.','',
        'Há 14.795.490 internações com marca de UTI e 14.890.642 com cobrança de UTI. A idade registrada neste arquivo tem mediana 39 no grupo de anos e 102 no grupo centenário. O campo VDRL informa a realização do exame. Os itens que exigiam positividade ficaram excluídos.','',
        '## Decisões por pergunta','']
    selected={x['id'] for x in sample['items']}
    for x in items:
        exp=x['expected'];conf=x.get('confirmation',{})
        rows.extend([f"### {x['id']} · {x['status']}"+(' · amostra' if x['id'] in selected else ''),'',x['original']['question'],''])
        if x['question']!=x['original']['question']:rows.extend(['Redação examinada — '+x['question'],''])
        rows.extend([x.get('manual_reason') or x['review']['reason'],''])
        if x.get('historical_expectation'):
            note=x['historical_expectation']
            actual=x['observed_reference_preview']
            rows.extend([f"Expectativa na nota original — {note}",f"Execução da candidata revisada — {actual['row_count']} linha(s). Prévia: {str(actual['rows'])[:390]}.",''])
        if x.get('resource_retry'):
            rows.extend(['Reexecução isolada após atingir o limite de recursos da primeira passagem.',''])
        if conf:rows.extend(['Conferência — '+conf.get('reason',''),''])
        if x.get('sampling_exclusion'):rows+=['Exclusão do sorteio — '+x['sampling_exclusion'],'']
        if not exp['ok']:rows+=['Falha de execução — '+exp['error'].splitlines()[0],'']
    (OUT/'validacao.md').write_text('\n'.join(rows))

if __name__=='__main__':main()

