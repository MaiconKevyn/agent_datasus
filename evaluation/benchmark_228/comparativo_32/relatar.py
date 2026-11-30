"""Relatório das quatro implementações sobre as 32 perguntas complementares."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

folder = Path(__file__).resolve().parent
csv.field_size_limit(sys.maxsize)


def records(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def number(x, precision=1):
    return f'{float(x):,.{precision}f}'.translate(str.maketrans('.,', ',.'))


def table(headers, body):
    return ['| ' + ' | '.join(headers) + ' |',
            '|' + '|'.join(['---'] + ['---:'] * (len(headers)-1)) + '|',
            *['| ' + ' | '.join(row) + ' |' for row in body], '']


def main():
    metrics = sorted(records(folder/'metricas.csv'), key=lambda row: -float(row['answer_accuracy']))
    agents = [m['agent'] for m in metrics]
    old = {m['agent']:m for m in records(folder.parent/'comparativo_atualizado/metricas.csv')}
    rows = records(folder/'resultados_individuais.csv')
    assert len(rows)==len({(r['id'],r['agent']) for r in rows})==128
    assert all(len({r['agent'] for r in rows if r['id']==qid})==4 for qid in {r['id'] for r in rows})
    by_agent = {a:[r for r in rows if r['agent']==a] for a in agents}
    questions = json.loads((folder/'amostra.json').read_text())['items']
    cells = {(r['id'], r['agent']):r['label'] for r in rows}
    with (folder/'comparacao_32.csv').open('w', newline='', encoding='utf-8-sig') as out:
        w = csv.writer(out)
        w.writerow(['ID', 'Pergunta', *agents])
        for item in questions:
            w.writerow([item['id'], item['question'], *[cells[item['id'],a] for a in agents]])
    ranking, quality, efficiency = [], [], []
    for m in metrics:
        a = m['agent']
        rr = by_agent[a]
        counts = Counter(r['label'] for r in rr)
        triple = sum(r['correct']=='1' and r['semantic']==r['result_accuracy']=='True' for r in rr)
        ranking.append([a, number(100*float(old[a]['answer_accuracy']),0)+'%', str(counts['Correct'])+'/32', number(100*float(m['answer_accuracy']),2)+'%',
                    str(counts['Partially Correct']),str(counts['Incorrect']),str(counts['Unanswered']),str(counts['Execution Error'])])
        quality.append([a, *[str(sum(r[k]=='True' for r in rr))+'/32' for k in ['execution','result_accuracy','semantic','complete']],
                        str(triple)+'/32',
                        str(sum(r['faithful']=='True' for r in rr))+'/'+m['n_grounding'],
                        str(sum(r['hallucination']=='True' for r in rr))+'/'+m['n_hallucination']])
        efficiency.append([a, *[number(m[k],2) for k in ('mean_latency','p50','p95','mean_llm_calls')],
                           number(m['total_tokens'],0) if m['total_tokens'] else '≥ '+number(m['observed_total_tokens'],0),
                           number(m['total_estimated_cost_usd'],5) if m['total_estimated_cost_usd'] else '≥ '+number(m['observed_total_cost_usd'],5)])
    lines=['# Quatro agentes nas 32 perguntas fora da amostra de ajustes','']
    scores = {a:sum(r['correct']=='1' for r in by_agent[a]) for a in agents}
    leaders = [a for a in agents if scores[a] == max(scores.values())]
    lines += ['A liderança em respostas corretas nesta amostra ficou com '+' e '.join(leaders)+' ('+str(max(scores.values()))+'/32). O agent_datasus acertou '+str(scores['agent_datasus'])+' das 32. As diferenças pareadas entre esse agente e cada líder estão na tabela abaixo.','']
    lines += table(['Agente','Acurácia nas 100 anteriores','Corretas nas 32','Acurácia nas 32','Parciais','Incorretas','Sem resposta','Erros'],ranking)
    lines += ['## Qualidade da consulta e da resposta','']
    lines += table(['Agente','SQL executado','Resultado equivalente','SQL semântico','Resposta completa','Resposta, SQL e resultado corretos','Fidelidade','Alucinação'],quality)
    lines += ['A fidelidade compara o texto aos dados obtidos pelo próprio agente. Fidelidade e alucinação usam as tentativas com julgamento conclusivo como denominador. A métrica conjunta exige resposta final correta, SQL semanticamente correto e equivalência do resultado na mesma pergunta.','','## Desempenho e eficiência','']
    lines += table(['Agente','Média (s)','Mediana (s)','p95 (s)','Chamadas por pergunta','Tokens nas 32','Custo estimado nas 32 (US$)'],efficiency)
    lines += ['O custo usa a tarifação congelada do benchmark e inclui apenas a inferência dos agentes. As latências do agent_datasus vêm da execução anterior, com quatro perguntas em paralelo. Na nova rodada, até quatro processos dividiram o computador entre as três implementações.','','## Comparação pareada com agent_datasus','']
    paired=records(folder/'pares.csv')
    lines += table(['Outro agente','Ambos acertaram','Só agent_datasus','Só o outro','Nenhum acertou','p de McNemar'],
                   [[r['agent_b'],r['both'],r['only_a'],r['only_b'],r['neither'],number(r['mcnemar_exact_p'],3)] for r in paired if r['agent_a']=='agent_datasus'])
    refusals = [g['id'] for g in questions if cells[g['id'],'agent_datasus']=='Unanswered']
    lines += ['Entre as '+str(len(refusals))+' perguntas em que agent_datasus se absteve ou pediu esclarecimento, '+', '.join(a+' acertou '+str(sum(cells[q,a]=='Correct' for q in refusals)) for a in agents if a!='agent_datasus')+'.','']
    lines += ['O teste exato de McNemar é bicaudal e usa somente as perguntas nas quais os dois agentes divergiram. As comparações são exploratórias.','','## Procedência','',
              'Foram mantidas as 32 perguntas elegíveis que ficaram fora das 100, o gabarito e o arquivo DuckDB SIHRD9. As 32 tentativas e os 32 pareceres de agent_datasus são cópias verificadas da auditoria anterior. Os outros três agentes geraram 96 respostas novas, uma sessão independente por pergunta. Os arquivos de código e as dependências registrados para esses agentes coincidem com os da comparação das 100. O modelo foi gpt-6-luna para a geração e para o juiz. Os agentes receberam a pergunta e seus contextos usuais. As notas consideram o texto efetivamente entregue, com reexecução de SQL, conferência de fidelidade e reconciliação conforme o protocolo anterior.','','As perguntas pertencem à coleção já revisada. A comparação mede transferência para o complemento das 100 neste banco. A distribuição de tipos de pergunta e a variabilidade do modelo limitam a extrapolação para produção. Os catálogos SIHRD9 carregados pelos motores SUS de health-system-chatbot e text-to-sql-chatbot incluem cinco exemplos resolvidos cada. Nenhum dos 32 enunciados aparece literalmente nesses catálogos após normalização de caixa, acentos e pontuação. Essa verificação não exclui exemplos com a mesma intenção escritos de outra forma.','','[Métricas completas](metricas.csv) · [Comparação por pergunta](comparacao_32.csv) · [128 respostas individuais](resultados_individuais.csv) · [Comparações pareadas](pares.csv) · [Desempenho por categoria e dificuldade](estratos.csv) · [Versões avaliadas](versions.json) · [Amostra e referência](amostra.json).','']
    (folder/'relatorio.md').write_text('\n'.join(lines))


if __name__=='__main__':
    main()
