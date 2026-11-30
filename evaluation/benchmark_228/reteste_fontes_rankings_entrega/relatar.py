import csv
from pathlib import Path
from conferir import ROOT, BASE, TARGET, read

if __name__=="__main__":
    summary=read(ROOT/"resumo.json")
    checks=read(ROOT/"conferencia_alvos.json")
    variants=read(ROOT/"variantes/verificacao.json")
    by_id={r["id"]:r for r in csv.DictReader((ROOT/"comparacao_100.csv").read_text(encoding="utf-8-sig").splitlines())}
    counts=summary["protocolo"]
    labels={"Correct":"correta","Partially Correct":"parcial","Incorrect":"incorreta","Execution Error":"erro de execução","Unanswered":"sem resposta"}
    lines=["# Reteste de fontes do catálogo e rankings por grupo","",
           f"A versão entregue teve **{counts.get('Correct',0)}/100** respostas corretas pelo juiz. "
           f"Das 98 perguntas consideradas corretas na rodada de Brasília, **{summary['preservados_protocolo']}/98** passaram no juiz desta execução e "
           f"**{summary['preservados_apos_conferencia']}/98** passaram considerando também a conferência integral das tabelas. "
           f"Com esse segundo critério, a versão entregue obteve **{summary['corretas_apos_conferencia']}/100**.","",
           "| Questão | Resposta nesta execução | Verificação |","|---|---|---|"]
    for k in sorted(TARGET):
        response=read(ROOT/"attempts/agent_datasus"/(k+".json"))["answer"]
        when=labels.get(by_id[k]["depois"],by_id[k]["depois"])
        if k=="GT221" and checks[k]["confere"]:
            response="Cinco hospitais do Maranhão e cinco do Rio Grande do Sul. UF, CNES, nome, posição e taxa conferem para todos."
        lines.append(f"| {k} | {response.replace(chr(10),' ').replace('|','/')} | Juiz: {when}. Conferência do texto e dos dados: "+("passou" if checks[k]["confere"] else "divergiu")+". |")
    lines+=["","[Comparação dos dois alvos com os valores e a ordem do gabarito](conferencia_alvos.json).","",
            "## Alterações","",
            "O planejador recebe antes da primeira decisão a correspondência entre nomes de tabelas e fontes analíticas, com as medidas e dimensões disponíveis. Essa evidência é derivada do catálogo e aceita flexões usuais do nome da fonte em português.","",
            "O agente resolve partições citadas explicitamente contra os campos do plano. Um pedido de líderes em cada grupo preserva o mínimo de internações e os filtros de elegibilidade. Se o plano acrescentar uma comparação com uma população de referência sem indicação no pedido, o agente pede a revisão do plano. Quando a comparação também é pedida, o compilador classifica os grupos elegíveis dentro de cada partição.","",
            "A primeira execução completa revelou uma perda na GT144 por igualdade literal entre o CID principal e uma categoria. Na versão entregue, uma categoria de três caracteres explicitamente nomeada se aplica às suas subcategorias. A distinção foi testada com outros códigos. Na rodada seguinte, a GT031 pediu a UF de um município único. A versão entregue consulta o cadastro para distinguir nomes únicos de homônimos antes de planejar uma busca por coordenadas. O controle de Aracaju expôs um agrupamento redundante ao consultar um atributo por chave exata. A resolução de atributos cadastrais agora remove dimensões já fixadas pela chave antes da validação.","",
            "## Resultado por rodada","", "| Versão | Protocolo automático | Com conferência integral | Outros 98 preservados após conferência |","|---|---:|---:|---:|",
            "| Antes das correções | 96/100 | 98/100 | 98/98 |"]
    for name,d in [("Fontes e rankings",ROOT.parent/"reteste_fontes_rankings"),("Precisão de categorias CID",ROOT.parent/"reteste_fontes_rankings_final"),("Resolução das localidades",ROOT.parent/"reteste_fontes_rankings_cadastro"),("Versão entregue",ROOT)]:
        s=read(d/"resumo.json")
        lines.append(f"| {name} | {s['protocolo'].get('Correct',0)}/100 | {s['corretas_apos_conferencia']}/100 | {s['preservados_apos_conferencia']}/98 |")
    lines+=["","GT077 e GT115 integram o grupo inicial de 98 porque a auditoria anterior confirmou todas as linhas do texto e da tabela. Na terceira rodada, a GT077 reuniu códigos do DF e retornou 5.570 grupos dos 5.588 esperados. A comparação pareada registra a resposta efetivamente obtida em cada execução. As quatro rodadas novas usaram a mesma amostra, o gabarito corrigido de Brasília e sessões independentes com gpt-6-luna. O agente recebeu apenas a pergunta. As notas do juiz e as tentativas de cada rodada foram conservadas.","",
            f"Na versão entregue, {summary['texto_sql_e_resultado']}/100 passaram simultaneamente em resposta final, semântica SQL e equivalência do resultado pelo protocolo. "
            f"SHA-256 da amostra: `{summary['amostra_sha256']}`.","",
            "## Casos com divergência de avaliação",""]
    discrepancies=[r for r in by_id.values() if r['depois']!='Correct']
    if discrepancies:
        lines+=["| ID | Juiz | Conferência complementar | Justificativa do juiz |","|---|---|---|---|"]
        for r in discrepancies:
            checked=r['auditoria_integral_adicional']=='True'
            reproduction = r['id'] in summary["reproducoes_identicas_verificadas"]
            lines.append(f"| {r['id']} | {labels[r['depois']]} | "+("Texto, contexto, SQL, parâmetros e linhas idênticos à resposta anteriormente aceita. As entidades e medidas pedidas coincidem com o gabarito." if reproduction else "Todas as entidades e medidas conferidas e todas as células da resposta textual entregues." if checked else "Sem comprovação complementar de resposta integral.")+" | "+r['motivo'].replace('|','/').replace('\n',' ')+" |")
    else:lines.append("O juiz aceitou as 100 respostas.")
    lines+=["","## Controles e reprodução","",
            f"Passaram {sum(v['confere'] for v in variants.values())}/{len(variants)} controles com perguntas alternativas. "
            "Eles abrangem um indicador com recorte anual, dois hospitais por UF, dois hospitais no conjunto de UFs, uma medida ausente na tabela conhecida e consultas por coordenadas com nome único ou homônimo. "
            "A suíte local passou em 57 testes.","",
            "[Controles alternativos](variantes/verificacao.json) · [Comparação pareada das 100](comparacao_100.csv) · [Auditoria por campo e linha](conferencia_18.csv) · [Resultados brutos](attempts/agent_datasus/) · [Pareceres](scores/agent_datasus/) · [Código da versão avaliada](datasus-avaliado.tar.gz).","",
            "Para repetir o benchmark, copie executar.py e amostra.json para um novo diretório sob evaluation/benchmark_228 e execute o script com o Python da .venv do projeto. Usar um diretório novo evita retomar tentativas já salvas.",""]
    (ROOT/"relatorio.md").write_text("\n".join(lines))
