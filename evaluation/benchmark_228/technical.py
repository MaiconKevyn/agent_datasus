import csv
import itertools
from collections import Counter
from common import *

def csv_rows(name):
    with (OUT/name).open() as f:return list(csv.DictReader(f))

def number(x,d=2):
    return 'n/d' if x in (None,'') else f'{float(x):.{d}f}'.replace('.',',')

def pct(x):
    return 'n/d' if x in (None,'') else f'{100*float(x):.1f}%'.replace('.',',')

def table(headers,rows):
    return ['| '+' | '.join(headers)+' |','|'+'|'.join('---' for _ in headers)+'|',*['| '+' | '.join(map(str,r))+' |' for r in rows],'']

def main():
    metrics=csv_rows('metricas.csv');cases=csv_rows('resultados_individuais.csv');pairs=csv_rows('pares.csv');strata=csv_rows('estratos.csv')
    metrics.sort(key=lambda m:(-float(m['answer_accuracy']),-float(m['sql_result_accuracy']),float(m['p50'])))
    overlap=read(OUT/'sobreposicao.json');causes=read(OUT/'causas.json')
    versions=read(OUT/'versions.json');sample=read(OUT/'amostra.json')
    lines=['# Benchmark de agentes Text-to-SQL no SIH-RD','',f"**{metrics[0]['agent']} teve a maior acurácia textual observada, com {pct(metrics[0]['answer_accuracy'])} de respostas corretas.** A avaliação inclui {len(cases)} tentativas dos quatro agentes e as mesmas 100 perguntas em todos os denominadores. A recomendação prioriza resposta integralmente correta. SQL, latência e custo ajudam a decidir entre sistemas próximos.",'',
        '![Comparativo de acurácia, latência, tokens e custo](comparativo.png)','','## Ranking e desempenho','']
    lines+=table(['Posição','Implementação','Resposta correta','SQL equivalente','p50 (s)','p95 (s)','Chamadas/pergunta','Custo/100 (US$)'],
        [[i,m['agent'],pct(m['answer_accuracy']),pct(m['sql_result_accuracy']),number(m['p50']),number(m['p95']),number(m['mean_llm_calls']),number(m['total_estimated_cost_usd'],4)] for i,m in enumerate(metrics,1)])
    lines+=['Ordenação por acurácia textual, com equivalência de resultado SQL e depois latência mediana para desempate. A classificação descreve esta rodada. Cada pergunta teve uma sessão por implementação, o que permite medir cobertura, erros e recusas, mas deixa a variabilidade entre repetições da mesma pergunta em aberto.','',
        '## Gabarito e condições','',f"Das 228 perguntas auditadas, {sample['eligible']} eram elegíveis para o sorteio após revisão e exclusões de amostragem. A alocação proporcional por dificuldade e categoria usou seed 42. Foram excluídas referências sem confirmação. Os SQLs utilizados foram executados sobre o mesmo arquivo físico de 211.824.495 AIHs. O manifesto contém o SHA-256 do DuckDB, as versões dos pacotes e o código local empregado.",'',
        'Os modelos de geração, reparo quando acionado, síntese e julgamento foram gpt-6-luna. Cada worker recebeu somente a pergunta e um identificador opaco. A latência inclui o tempo de resposta do provedor e as consultas sob concorrência de quatro agentes. A inferência usou esforço baixo. Houve uma falha de inicialização do adaptador SQLAlchemy/DuckDB antes de entrar no agente na primeira pergunta. A configuração de abertura foi corrigida e a sessão desse agente foi iniciada. O log preserva o diagnóstico. Os smoke tests e esta falha de preparação ficam fora das 400 tentativas analíticas.','',
        '## Arquiteturas testadas','',
        '| Implementação | Versão local | Caminho de resposta |','|---|---|---|']
    architecture={'agent_datasus':'Planner com Responses API e plano tipado. Compilador determinístico limitado ao catálogo de medidas e dimensões, até duas tentativas de planejamento e renderização local.',
        'agent-txt2sql-langgraph':'SimpleAgentOrchestrator da branch simple_agent. SimpleSQLAgent faz interpretação, SQL estruturado, EXPLAIN, execução, eventual reparo e redação. O contexto usa inventário de schema do repositório e consultas a dimensões. O caminho de produção examinado dispensa o grafo legado.',
        'health-system-chatbot':'Ponto de entrada run_chat do produto com motor SUS. Vinculação de valores, geração estruturada, validação SQL do host, execução controlada, reparos e redação. Pode usar resumo de execução quando a síntese falha.',
        'text-to-sql-chatbot':'TextToSQLAgent.ask, rota de pergunta independente. Catálogo SIHRD9, vinculação de valores, SQL estruturado, EXPLAIN, execução e reparo, seguido de síntese. A conexão oferece o alias temporário internacoes.'}
    for m in metrics:
        s=m['agent'];v=versions[s];lines.append(f"| {s} | {v['branch']} · {v['commit'][:10]} | {architecture[s]} |")
    lines+=['','O código efetivo inclui alterações locais que não aparecem no hash do commit. Os arquivos runtime.tar.gz e os hashes de fonte registram esse estado. Os modos de tema, painel, conversa longa e o motor legacy do health-system-chatbot estão fora do percurso de pergunta independente avaliado.','',
            '## Confiabilidade e eficiência','']
    fields=[('sql_execution_success_rate','Execução SQL',pct),('strict_sql_result_accuracy','Equivalência tabular estrita',pct),('sql_result_accuracy','Equivalência do resultado SQL',pct),('semantic_correctness','Semântica SQL',pct),('answer_accuracy','Acurácia textual',pct),('answer_completeness','Completude',pct),('faithfulness','Fidelidade entre avaliáveis',pct),('hallucination_rate','Alucinação entre avaliáveis',pct),('n_grounding','Respostas avaliáveis para fidelidade',str),('n_hallucination','Respostas avaliáveis para alucinação',str),('partial_answer_rate','Parciais',pct),('unanswered_rate','Sem resposta',pct),('error_rate','Erros de execução',pct),('incorrect_rate','Incorretas',pct),('mean_latency','Latência média (s)',number),('p50','p50 (s)',number),('p90','p90 (s)',number),('p95','p95 (s)',number),('maximum','Máxima (s)',number),('mean_cold_wall','Tempo médio incluindo inicialização (s)',number),('mean_sql_seconds','Tempo SQL médio observado (s)',number),('n_sql_seconds','Tentativas com tempo SQL',str),('mean_llm_calls','Chamadas médias',number),('mean_input_tokens','Tokens médios de entrada',number),('mean_output_tokens','Tokens médios de saída',number),('total_tokens','Tokens totais',str),('observed_total_tokens','Tokens com telemetria observada',str),('observed_total_cost_usd','US$ estimados das chamadas observadas',lambda x:number(x,4)),('n_token_records','Tentativas com tokens completos',str),('estimated_cost_per_question_usd','US$ por pergunta',lambda x:number(x,6)),('total_estimated_cost_usd','US$ totais',lambda x:number(x,4)),('r_calls_latency','Correlação chamadas × latência',number),('r_calls_accuracy','Correlação chamadas × acerto',number)]
    lines+=table(['Métrica',*[m['agent'] for m in metrics]],[[label,*[func(m[k]) or 'n/d' for m in metrics]] for k,label,func in fields])
    lines+=['A acurácia geral usa as 100 tentativas por agente. As métricas condicionais de fidelidade e alucinação usam a contagem avaliável mostrada na tabela. Uma resposta pode ser fiel ao resultado de uma consulta que filtrou os dados errados. A correlação é descritiva, pois perguntas difíceis podem exigir mais reparos e tempo. Fórmulas, condições e preços constam na [metodologia](../README.md).','',
        '## Comparações pareadas','']
    lines+=table(['A','B','Ambos acertaram','Só A','Só B','Nenhum','Δ A−B (p.p.)','p exato'],[[p['agent_a'],p['agent_b'],p['both'],p['only_a'],p['only_b'],p['neither'],number(p['difference_pp'],0),number(p['mcnemar_exact_p'],4)] for p in pairs])
    lines+=['McNemar exato bicaudal sobre os pares discordantes. Os valores p são exploratórios e não receberam correção para as seis comparações.','','## Categorias e dificuldades','']
    for dim in ('difficulty','category'):
        keys=sorted({s['stratum'] for s in strata if s['dimension']==dim})
        index={(s['agent'],s['stratum']):s for s in strata if s['dimension']==dim}
        lines+=table(['Dificuldade' if dim=='difficulty' else 'Categoria','N',*[m['agent'] for m in metrics]],[[k,index[(metrics[0]['agent'],k)]['n'],*[pct(index[(m['agent'],k)]['answer_accuracy']) for m in metrics]] for k in keys])
    lines+=['As células mostram acurácia textual. Estratos pequenos têm grande incerteza. A planilha CSV estratos.csv também contém acurácia SQL e latência.','','## Perguntas concordantes e exclusivas','']
    for key in ['todos','nenhum',*['apenas '+m['agent'] for m in metrics]]:
        ids=overlap.get(key,[])
        lines.extend([f"**{key}** ({len(ids)}). "+(', '.join(ids) if ids else 'Nenhuma pergunta.'),''])
    lines+=['“Nenhum” significa que nenhuma implementação entregou resposta totalmente correta, incluindo os desfechos parciais. Todas as interseções outras que as acima estão em sobreposicao.json.','','## Falhas observadas','']
    for m in metrics:
        s=m['agent'];lines+=['### '+s,'']
        count=Counter(causes[s]);lines+=['Ocorrências por causa principal atribuída pelo juiz ou pelo estado de execução — '+', '.join(f'{c} ({n})' for c,n in count.most_common())+'.','']
        for cause,n in count.most_common(3):
            r=next(x for x in cases if x['agent']==s and x['correct']=='0' and x['cause']==cause)
            lines+=['- **'+r['id']+' · '+r['label']+'** — '+r['question']+' '+r['reason'][:530]]
        lines.append('')
    top,runner=metrics[:2]
    pair=next(p for p in pairs if {p['agent_a'],p['agent_b']}=={top['agent'],runner['agent']})
    discordant={pair['agent_a']:pair['only_a'],pair['agent_b']:pair['only_b']}
    lines+=['## Recomendação e explicações arquiteturais','',
        f"Recomendo {top['agent']} como primeira opção para este banco quando a prioridade é a correção. Os dois primeiros acertaram juntos {pair['both']} perguntas. Em {discordant[top['agent']]} apenas o primeiro acertou e em {discordant[runner['agent']]} apenas o segundo acertou. O teste pareado entre eles deu p = {number(pair['mcnemar_exact_p'],3)}. Essa amostra deixa incerteza sobre qual deles venceria em outro conjunto de perguntas.",'']
    index={m['agent']:m for m in metrics}
    for name in ('health-system-chatbot','text-to-sql-chatbot'):
        rr=[r for r in cases if r['agent']==name]
        gap=sum(r['result_accuracy']=='True' and r['correct']=='0' for r in rr)
        lines+= [f"- **{name}** obteve SQL equivalente em {pct(index[name]['sql_result_accuracy'])} das perguntas. Em {gap} casos, a consulta chegou ao resultado esperado e o texto perdeu parte ou todo o crédito. Os exemplos de listas e séries incompletas apontam para a síntese textual como uma oportunidade de melhoria."]
    rr=[r for r in cases if r['agent']=='agent-txt2sql-langgraph' and r['label']=='Execution Error']
    bad=sum('Table with name internacoes does not exist' in (r['answer'] or '') for r in rr)
    lines+= [f"- **agent-txt2sql-langgraph** registrou {len(rr)} erros de execução. Em {bad}, o erro cita a tabela inexistente internacoes. O inventário estático usa o nome plural e o fato do SIHRD9 usa internacao. Essa discrepância oferece uma explicação verificável para essas falhas.",
        f"- **agent_datasus** deixou {pct(index['agent_datasus']['unanswered_rate'])} das perguntas sem resposta e teve p50 de {number(index['agent_datasus']['p50'])} s. A hipótese é que o catálogo fechado e a renderização determinística contribuam, respectivamente, para a menor cobertura e o menor número de chamadas. A rodada não isolou causalmente esses efeitos.",'',
        'A telemetria completa de GT197 não retornou para health-system-chatbot. Seu total de tokens e custo integrais ficam indisponíveis; as somas observadas são limites inferiores. As demais implementações tiveram uso documentado para as 100 perguntas. Os registros de execução distinguem falhas de consulta, recusas e respostas parciais.','']
    lines+=['## Limites de interpretação','',
        'O juiz semântico foi o mesmo modelo usado pelos agentes. A conferência numérica e a reexecução do SQL reduzem a dependência desse julgamento. Não houve adjudicação clínica independente. O banco, os catálogos e alguns padrões de pergunta já eram conhecidos dos projetos. O filtro de vazamento removeu correspondências detectadas com exemplos e totais explícitos, mas não estima desempenho em um banco novo. A distribuição da amostra representa o conjunto elegível após as exclusões.','',
        'Os valores de custo são estimativas de inferência, separados de faturamento, curadoria e avaliação. Execuções de referência, preparação do processo e juízo semântico não entram na latência conversacional. A concorrência simultânea no mesmo computador e o cache de prefixos do provedor afetam os tempos e o custo. [Tarifas da OpenAI](https://developers.openai.com/api/docs/pricing)','']
    count_old=len(list((OUT/'superseded').glob('*/*.json')))
    lines+=['## Revisões antes da pontuação','',f'Foram arquivadas {count_old} tentativas preliminares após a explicitação de recortes clínicos, unidade de contagem e escopo de rankings. As quatro implementações receberam a mesma nova redação em cada caso. O placar contém apenas os 400 registros da amostra final. Os 100 identificadores sorteados foram preservados.','',
        'A soma comum de DOUBLE variou com a ordem de acumulação em valores monetários grandes. A contraprova comparou soma compensada com soma em DECIMAL(18,2), verificou ausência de frações menores que um centavo em VAL_TOT e VAL_SP e reexecutou seis referências monetárias. Os valores foram apurados em reais nominais.','']
    (OUT/'relatorio_tecnico.md').write_text('\n'.join(lines))

if __name__=='__main__':main()

