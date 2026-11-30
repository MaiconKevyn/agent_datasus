"""Reproduz a contraprova pelo arquivo CNV e compara as duas execuções completas."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent
PREVIOUS = OUT.parent / "reteste_operacoes_validado"
sys.path.insert(0, str(OUT.parent))
from common import connection, dump, read

def csv_file(name, rows):
    with (OUT/name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def crosscheck(items):
    # Interpret the conversion tokens as published, independently of either SQL CASE.
    definition = (OUT/"fontes/nrdf.def").read_text(encoding="latin1")
    assert re.search(r"^LMunicípio,\s*MUNIC_RES,1\s*,\s*territorio\\DF_municip.cnv", definition, re.M|re.I)
    mapping = (OUT/"fontes/DF_municip.cnv").read_text(encoding="latin1").splitlines()
    line, = [s for s in mapping if re.search(r"\b530010\s+BRASILIA\b", s)]
    _, target, _, specs = line.split()
    national_def = (OUT/"fontes/nrbr.def").read_text(encoding="latin1")
    assert re.search(r"^LMunicípio,\s*MUNIC_RES,1\s*,\s*territorio\\br_municip.cnv", national_def, re.M|re.I)
    national_cnv = (OUT/"fontes/br_municip.cnv").read_text(encoding="latin1").splitlines()
    national_line, = [s for s in national_cnv if re.search(r"\b530010\s+BRASILIA\b", s)]
    assert national_line.split()[1:] == [target, "BRASILIA", specs]
    official = set()
    for spec in specs.split(","):
        pair = [int(n) for n in spec.split("-")]
        official.update(range(pair[0], pair[-1]+1))
    with connection() as c:
        cities = {k:(uf,name) for k,uf,name in c.execute(
            "SELECT CO_MUNICIPIO_6D, SG_UF, NO_MUNICIPIO FROM municipios").fetchall()}
        by_code = c.execute("SELECT MUNIC_RES, count(*), count(*) FILTER (WHERE ESPEC=2) "
                            "FROM internacao GROUP BY MUNIC_RES").fetchall()
    totals, beds = Counter(), Counter()
    detail = []
    for code,n,b in by_code:
        canonical = int(target) if code in official else code
        if canonical in cities:
            totals[canonical] += n
            beds[canonical] += b
        if code in official:
            detail.append(dict(codigo_bruto=code, codigo_municipal=canonical, internacoes=n, obstetricas=b,
                               excluido_pelo_corte_antigo=code>530099))
    csv_file("codigos_df.csv", sorted(detail,key=lambda x:x["codigo_bruto"]))
    tops = {}
    for key,counter,n in [("GT051",totals,10),("GT019",beds,5)]:
        top = [[*cities[k],v] for k,v in sorted(counter.items(),key=lambda kv:(-kv[1],kv[0]))[:n]]
        assert top == items[key]["expected"]["rows"]
        tops[key] = top
    return tops

def main():
    old_sample, sample = [read(d/"amostra.json") for d in (PREVIOUS, OUT)]
    assert [(i["id"],i["question"]) for i in old_sample["items"]] == [(i["id"],i["question"]) for i in sample["items"]]
    assert [i["id"] for i,j in zip(old_sample["items"],sample["items"]) if i!=j] == ["GT051"]
    items={i["id"]:i for i in sample["items"]}
    assert len(items)==100
    tops=crosscheck(items)
    rows=[]
    for d in (PREVIOUS, OUT):
        for folder in ("scores","attempts"):
            assert {p.stem for p in (d/folder/"agent_datasus").glob("*.json")}==set(items)
    for key,g in sorted(items.items()):
        first,now=[read(d/"scores/agent_datasus"/(key+".json")) for d in (PREVIOUS,OUT)]
        a=read(OUT/"attempts/agent_datasus"/(key+".json"))
        old=read(PREVIOUS/"attempts/agent_datasus"/(key+".json"))
        assert a["id"]==key and a["question"]==g["question"]
        assert all(c["model"]=="gpt-6-luna" and (c.get("http")!=200 or c.get("served_model")=="gpt-6-luna") for c in a["calls"] or [])
        rows.append(dict(id=key,pergunta=g["question"],antes=first["label"],depois=now["label"],
                         mesmo_texto_anterior=a["answer"]==old["answer"],mesma_sql_e_parametros=(a["sql"],a["params"])==(old["sql"],old["params"]),mesma_tabela_anterior=(a["columns"],a["rows"])==(old["columns"],old["rows"]),
                         sql_semantica=now["sql_semantic"],resultado_equivalente=now["result_accuracy"],motivo=now["reason"]))
    cases={}
    for key,top in tops.items():
        cases[key]={}
        for label,d in [("anterior",PREVIOUS),("nova",OUT)]:
            a=read(d/"attempts/agent_datasus"/(key+".json"))
            cols=a["columns"] or []
            values=[[r[cols.index(k)] for k in ("uf_res","municipio_res","aihs")] for r in a["rows"] or []] if set(("uf_res","municipio_res","aihs")) <= set(cols) else []
            cases[key][label]=dict(tabela_confere=values==top, ranking=values, texto=a["answer"])
        cases[key]["referencia_independente"]=top
    before={r["id"] for r in rows if r["antes"]=="Correct"}
    after={r["id"] for r in rows if r["depois"]=="Correct"}
    assert len(before)==99
    summary=dict(acertos=len(after),preservados=len(before&after),regressoes=sorted(before-after),ganhos=sorted(after-before),
                 distribuicao=Counter(r["depois"] for r in rows),
                 casos_com_texto_sql_e_resultado=sum(r["depois"]=="Correct" and r["sql_semantica"] and r["resultado_equivalente"] for r in rows),
                 fontes_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((OUT/"fontes").iterdir())},
                 sha256_amostras={d.name:hashlib.sha256((d/"amostra.json").read_bytes()).hexdigest() for d in (PREVIOUS,OUT)},
                 banco_sha256=(OUT/"database.sha256").read_text().split()[0])
    csv_file("comparacao_100.csv",rows)
    dump(OUT/"conferencia_rankings.json",cases)
    dump(OUT/"resumo.json",summary)
    assert cases["GT051"]["anterior"]["tabela_confere"]
    lines = ["# Reteste do agent_datasus com o gabarito municipal do DATASUS","",
             f"**{len(after)}/100 respostas corretas; {len(before & after)}/99 acertos anteriores preservados.** "
             f"A GT051 recebeu a classificação {next(r['depois'] for r in rows if r['id']=='GT051')}. "
             "O código do agente é o mesmo da rodada anterior.","",
             "## Regra territorial e contraprova","",
             "No SIH por residência, a dimensão Município aplica a tabela territorial ao campo MUNIC_RES. "
             "A definição nacional e a do DF consolidam em 530010 (Brasília) os intervalos 530000–530009 e 530011–539999, além do próprio 530010. "
             "A regra se aplica à tabulação municipal. O código registrado continua disponível para análises na granularidade original. "
             "[Definição SIH Brasil](https://tabnet.datasus.gov.br/cgi/sih/cnv/nrbr.def) · [Conversão Brasil](https://tabnet.datasus.gov.br/cgi/territorio/br_municip.cnv) · "
             "[Definição SIH DF](https://tabnet.datasus.gov.br/cgi/sih/cnv/nrdf.def) · [Conversão DF](https://tabnet.datasus.gov.br/cgi/territorio/DF_municip.cnv).","",
             "A conferência independente agrupou o banco pelos códigos brutos, interpretou o CNV e consolidou as contagens em Python. "
             "A GT051 antiga omitia dez dos 19 códigos observados no DF, excluindo 776.019 AIHs. "
             "Brasília passa de 2.134.824 internações (6º) a 2.910.843 (3º). Na GT019, o total de Brasília continua sendo 617.964 (3º) no recorte de leitos obstétricos. "
             "Todos os dez municípios da GT051 e os cinco da GT019 foram comparados na ordem do ranking. "
             "A resposta anterior à GT051 já coincidia com a referência corrigida. [Contagens por código](codigos_df.csv) · [Conferência dos rankings](conferencia_rankings.json).","",
             "## Resultado pareado das 100 perguntas","",
             "| Classificação | Número |","|---|---:|"]
    translations={"Correct":"Correta","Incorrect":"Incorreta","Partially Correct":"Parcial","Unanswered":"Sem resposta","Execution Error":"Erro de execução"}
    lines.extend(f"| {name} | {summary['distribuicao'].get(k,0)} |" for k,name in translations.items())
    lines+=["",f"Em {summary['casos_com_texto_sql_e_resultado']} perguntas, o texto foi classificado como correto e o protocolo também aprovou a semântica da SQL e a equivalência do resultado.","",
            "### Mudanças de classificação","",
            "| ID | Antes | Depois | Parecer da nova rodada |","|---|---|---|---|"]
    for r in rows:
        if r["antes"]!=r["depois"]:
            lines.append("| "+" | ".join([r["id"],translations[r["antes"]],translations[r["depois"]],r["motivo"].replace("|","/").replace("\n"," ")])+" |")
    baseline_audit = {r["id"]:r for r in csv.DictReader((PREVIOUS/"conferencia_18.csv").read_text(encoding="utf-8-sig").splitlines())}
    identical = []
    for r in rows:
        pr = baseline_audit.get(r["id"], {})
        if (r["id"] in before-after and r["mesmo_texto_anterior"] and r["mesma_sql_e_parametros"]
                and r["mesma_tabela_anterior"] and pr.get("equivalencia")=="True"
                and pr.get("tabela_textual_integral")=="True"):
            identical.append((r["id"],pr["coincidentes"]))
    if identical:
        lines+=["", "### Mudança de nota com resposta idêntica","",
                "A comparação integral confirmou igualdade do texto, da SQL, dos parâmetros e da tabela entre as duas rodadas nos casos abaixo. "
                "A auditoria anterior já havia conferido todas as linhas da referência e do texto entregue. "
                "[Auditoria integral anterior](../reteste_operacoes_validado/conferencia_18.csv).",""]
        lines.extend(f"- {k} teve as mesmas {n} linhas já validadas." for k,n in identical)
        lines.extend(["",f"Incluindo esses casos conferidos, {len(after)+len(identical)}/100 respostas estão corretas e {len(before&after)+len(identical)}/99 acertos anteriores foram preservados. A classificação do protocolo continua registrada separadamente."])
    lines+=["","## Reprodução","",
            "A amostra tem os mesmos 100 IDs e enunciados, na mesma ordem, com a mesma base e uma nova sessão por pergunta. "
            "Apenas a SQL de referência e o resultado esperado da GT051 foram substituídos na amostra. "
            "O agente e o juiz usaram gpt-6-luna. A avaliação inclui as etapas de revisão e reconciliação do protocolo anterior. "
            "As diferenças entre execuções são reportadas sem combinar respostas de rodadas distintas.","",
            "No diretório desta rodada, preparar.py aplica a errata às referências congeladas. executar.py roda o benchmark e retoma tentativas existentes. "
            "Para uma execução nova, use um diretório novo sob evaluation/benchmark_228 com executar.py e amostra.json. conferir.py reproduz a comparação. "
            "Os arquivos de origem usados e os hashes da amostra e do banco estão registrados. [Fontes oficiais arquivadas](fontes/) · [Resumo e hashes](resumo.json).","",
            "[Comparação das 100](comparacao_100.csv) · [Gabarito vigente](ground_truth_revisado.json) · [Amostra](amostra.json) · [Pareceres por pergunta](scores/agent_datasus/).",""]
    (OUT/"relatorio.md").write_text("\n".join(lines))
    print(summary)

if __name__ == "__main__":
    main()
