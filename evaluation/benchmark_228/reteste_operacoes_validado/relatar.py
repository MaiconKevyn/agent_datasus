from pathlib import Path
from collections import Counter
import csv
import hashlib
import json

from conferir import HERE, BASE, read


def csvrows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    compare=csvrows(HERE/"comparacao_100.csv")
    checks=csvrows(HERE/"conferencia_18.csv")
    before={r["id"]:r for r in csvrows(BASE/"comparacao_100.csv")}
    approved={r["id"] for r in compare if r["depois"]=="Correct"}
    previous={r["id"] for r in compare if r["antes"]=="Correct"}
    projected={r["id"] for r in checks if r["equivalencia"]=="True" and r["tabela_textual_integral"]!="False"}
    # Extra positive evidence for complete long answers only when all text cells also matched.
    verified_extra={r["id"] for r in checks if r["id"] not in approved and r["equivalencia"]=="True" and r["tabela_textual_integral"]=="True"}
    totals=read(HERE/"resumo.json")
    outcomes=totals["distribuicao"]
    lines=["# Reteste das operações analíticas do agent_datasus","",
           f"A última execução obteve **{len(approved)}/100** pelo protocolo congelado. Preservou **{len(previous & approved)}/83** acertos e recuperou **{len(approved-previous)}/17** falhas. As respostas corretas com concordância de semântica e resultado SQL somaram **{totals['texto_e_sql']}**.","",
           "| Rodada completa | Acertos pelo protocolo | Dos 83 preservados | Das 17 recuperadas |",
           "|---|---:|---:|---:|"]
    for label,d in [("Antes",BASE),("Operações analíticas",HERE.parent/"reteste_operacoes"),
                    ("Revisão de recusas",HERE.parent/"reteste_operacoes_final"),("Versão entregue",HERE)]:
        if d==BASE:
            c=previous
        else:
            c={p.stem for p in (d/"scores/agent_datasus").glob("*.json") if read(p)["label"]=="Correct"}
        lines.append(f"| {label} | {len(c)} | {len(c & previous)} | {len(c-previous)} |")
    lines+=["","## Conferência por pergunta","",
            f"Os grupos históricos de 18 acertos originais e 15 recusas recuperadas mantiveram, respectivamente, {sum(k in approved for k,r in before.items() if r['coorte']=='originais')}/18 e {sum(k in approved for k,r in before.items() if r['coorte']=='recuperadas')}/15. GT179 recebeu a classificação {next(r['depois'] for r in compare if r['id']=='GT179')}.","",
            "| Questão com pendência na última execução | Classificação | Motivo do avaliador |",
            "|---|---|---|"]
    for r in compare:
        if r["depois"]!="Correct":
            lines.append(f"| {r['id']} | {r['depois']} | "+r["motivo"].replace("|","/").replace("\n"," ")+" |")
    lines+=["", "## Conferência integral dos resultados","",
            "As 17 falhas e a GT115 também foram conferidas por comparação de todas as combinações de entidades e medidas solicitadas, com multiplicidade e duas casas decimais. Nas tabelas longas, cada célula do texto foi confrontada com a linha correspondente da consulta. A auditoria normaliza espaços em torno de barras, rótulos de faixas equivalentes e descrições oficiais ou abreviadas de um mesmo CID. A equivalência refere-se aos campos identificados no CSV.","",
            f"Dos 18 casos, **{len(projected)}/18** tiveram todas as linhas requeridas equivalentes. Em {len(verified_extra)} casos a conferência integral encontrou resposta completa onde o juiz não deu acerto ({', '.join(sorted(verified_extra)) or 'nenhum'}). Somar somente esses casos aos acertos oficiais dá {len(approved|verified_extra)}/100. O parecer oficial de cada execução foi preservado.",""]
    for k in ("GT063","GT077","GT115","GT129","GT205","GT211"):
        r=next(x for x in checks if x["id"]==k)
        lines.append(f"- {k} entregou {r['linhas_saída']} linhas. {r['coincidentes']} coincidem com a referência nos campos conferidos.")
    lines+=["", "Na GT051, nove dos dez pares município/UF e contagem coincidem. A regra que a GT019 exige atribui todo o intervalo 530000–539999 a Brasília. A GT051 considera apenas 530000–530099. No banco, as duas definições produzem 2.910.843 e 2.134.824 AIHs, respectivamente. O agente mantém a primeira definição de forma consistente. [Contraprova dos dados](../reteste_cid_cobertura/contraprovas_dados.json)",
            "", "## Implementação e controles", "",
            "O compilador combina agregações para calcular diferenças entre períodos, referências ponderadas antes dos cortes de volume, interseções de rankings, quantis e médias móveis. Nos extremos por grupo, empates preservam todos os líderes, salvo desempate solicitado. Contagens distintas particionam as chaves de AIH em faixas mutuamente exclusivas antes de consolidar os resultados. A amostragem escolhe somente as fronteiras. Cada registro participa do cálculo exato.",
            "", "A interface pagina 50 linhas por vez. A resposta e o resultado estruturado admitem até 30.000 grupos por padrão e sinalizam truncamento. Uma listagem de valores distintos respeita marcadores de ausência. O agente consulta as medidas, tabelas e dimensões do catálogo antes de manter uma recusa com evidência de que a pergunta pode ser atendida.",
            "", "Foram executados 51 testes locais. A navegação entre páginas foi verificada no Chrome com a resposta de 8.571 códigos.",
            "", "## Protocolo e artefatos","",
            f"As três rodadas completas repetiram os 100 IDs com o modelo gpt-6-luna em sessões independentes, a mesma base em modo somente leitura e o mesmo juiz. Amostra SHA-256 `{hashlib.sha256((HERE/'amostra.json').read_bytes()).hexdigest()}`. Banco SHA-256 `{(HERE/'database.sha256').read_text().split()[0]}`. A amostra foi usada durante o desenvolvimento. Cada rodada contém uma resposta nova por pergunta.",
            "", "[Comparação das 100](comparacao_100.csv) · [Auditoria dos 18 casos](conferencia_18.csv) · [Tentativas](attempts/agent_datasus/) · [Pareceres do protocolo](scores/agent_datasus/) · [Código executado](datasus-avaliado.tar.gz)",""]
    (HERE/'relatorio.md').write_text("\n".join(lines))
    print('Auditoria adicional:',sorted(verified_extra),'perdas oficiais:',sorted(previous-approved))

if __name__=="__main__":
    main()
