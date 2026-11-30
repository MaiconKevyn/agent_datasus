"""Pair all frozen question IDs across runs. No part of this script is imported by the chatbot."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
FOLDERS = {
    "original": BASE / "results", "cadastros": BASE / "reteste_cadastros",
    "antes": BASE / "reteste_agrupamentos_final", "cid": BASE / "reteste_dicionario", "analitica": BASE / "reteste_cobertura_analitica", "normalizacao": BASE / "reteste_cid_final", "final": OUT,
}
LABELS = {"Correct": "Correta", "Partially Correct": "Parcial", "Incorrect": "Incorreta",
          "Unanswered": "Sem resposta", "Execution Error": "Erro de execução"}
AGENT = "agent_datasus"


def load(path):
    return json.loads(path.read_text())


def save_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def main():
    notes = load(OUT / "notas_falhas.json")
    sample = (OUT / "amostra.json").read_bytes()
    items = json.loads(sample)["items"]
    ids = {x["id"] for x in items}
    assert len(ids) == len(items) == 100
    db_hash = (OUT / "database.sha256").read_text().split()[0]
    for path in FOLDERS.values():
        assert sample == (path / "amostra.json").read_bytes()
        assert db_hash == (path / "database.sha256").read_text().split()[0]
        for kind in ("attempts", "scores"):
            assert {p.stem for p in (path / kind / AGENT).glob("*.json")} == ids
    rows, failures, trace = [], [], []
    for item in sorted(items, key=lambda g: g["id"]):
        key = item["id"]
        row = dict(id=key, pergunta=item["question"])
        for phase, path in FOLDERS.items():
            a = load(path / "attempts" / AGENT / (key + ".json"))
            j = load(path / "scores" / AGENT / (key + ".json"))
            assert a["id"] == j["id"] == key and a["question"] == item["question"]
            assert all(c["model"] == "gpt-6-luna" and (c.get("http") != 200 or c.get("served_model") == "gpt-6-luna")
                       for c in a["calls"] or [])
            row[phase] = j["label"]
            if phase in ("cid", "analitica", "normalizacao", "final"):
                row["resposta_" + phase] = a["answer"]
                row["parecer_" + phase] = j["reason"]
                if key in {"GT143", "GT179"}:
                    expected = item["expected"]["rows"]
                    if key == "GT143":
                        value = expected[0][0]
                        passed = a["rows"] == expected and f"{value:,}".replace(",", ".") in a["answer"] and "I64" in (a["params"] or [])
                    else:
                        passed = (len(a["rows"] or []) == len(expected)
                                  and sorted((v[0],round(v[-1],2)) for v in a["rows"] or []) == sorted(map(tuple,expected))
                                  and all(any(name in line and f"{rate:.2f}".replace(".",",") in line for line in a["answer"].splitlines())
                                          for name,rate in expected))
                    trace.append(dict(rodada=phase, id=key, confere=passed, resposta=a["answer"], parametros=a["params"]))
        row["coorte"] = ("originais" if row["original"] == "Correct" else
                         "recuperadas" if row["original"] == "Unanswered" and row["cadastros"] == "Correct" else "")
        rows.append(row)
        if row["final"] != "Correct":
            group, diagnosis, change = notes[key]
            failures.append(dict(id=key, classe=row["final"], pergunta=item["question"], familia=group,
                                 diagnostico=diagnosis, mudanca_a_validar=change, texto=a["answer"],
                                 parecer=j["reason"], estado=a["state"], sql=a.get("sql"), parametros=a.get("params"),
                                 linhas_entregues=len(a.get("rows") or []), linhas_referencia=len(item["expected"]["rows"]),
                                 sql_referencia=item["sql"]))
    assert {r["id"] for r in failures} == set(notes)
    save_csv(OUT / "comparacao_100.csv", rows)
    save_csv(OUT / "auditoria_falhas.csv", failures)
    (OUT / "conferencia_cid_raca.json").write_text(json.dumps(trace,ensure_ascii=False,indent=2))
    report = ["# Reteste da consulta ao CID e das operações analíticas", "",
              "| Resultado | Antes | Consulta prévia ao CID | Ampliação analítica | Normalização | Versão final |", "|---|---:|---:|---:|---:|---:|"]
    for label, description in LABELS.items():
        report.append("| " + description + " | " + " | ".join(str(sum(r[p]==label for r in rows)) for p in ("antes","cid","analitica","normalizacao","final")) + " |")
    report += ["", "| Grupo previamente definido | Antes | Consulta prévia ao CID | Ampliação analítica | Normalização | Final | Perdas finais |", "|---|---:|---:|---:|---:|---:|---|"]
    for group, n in [("originais",18),("recuperadas",15),("GT179",1)]:
        selected = [r for r in rows if r["coorte"] == group or r["id"] == group]
        assert len(selected) == n
        scores = [f"{sum(r[p]=='Correct' for r in selected)}/{n}" for p in ("antes","cid","analitica","normalizacao","final")]
        missed = [r["id"] for r in selected if r["final"]!="Correct"]
        report.append("| " + group + " | " + " | ".join(scores) + " | " + (", ".join(missed) or "Nenhuma") + " |")
    report += ["", "## Correção e verificação", "",
               "O planejador recebe, antes da primeira decisão, nomes oficiais e sinônimos encontrados na pergunta por correspondência de palavras normalizadas. O dicionário conserva todas as opções de termos ambíguos e privilegia o trecho mais específico. O plano tipado continua responsável pelos demais filtros, pela medida e pelo uso do diagnóstico no papel solicitado.",
               "", "[Conferência numérica de GT143 e GT179](conferencia_cid_raca.json) · [Perguntas alternativas e controle de escopo](parafrases/verificacao.json)", "",
               "## O que mudou após examinar a primeira rodada", "",
               "A resposta passou a exibir todas as linhas devolvidas pelo banco, com aviso quando a consulta atinge o limite de 50. O catálogo passou a distinguir leitos da AIH de especialidades do CNES, verificar o perfil de idade em anos e representar, entre outros campos, UTI, diagnósticos secundários e valores profissionais. A soma monetária arredonda cada registro em centavos antes da agregação. O compilador aceita faixas de idade configuráveis, percentuais globais ou por partição, volume mínimo por grupo, rankings por partição e empates. Outra revisão normalizou pontos nos CIDs, distinguiu código e nome de leito, incorporou dicionários suplementares, tratou as regiões administrativas do DF e completou chaves de agrupamento. A última iteração distinguiu ausência de código de ausência de descrição, incluiu o histórico inteiro do hospital ao verificar ausência de óbitos ou UTI, e passou a mostrar o total de contagens aditivas para grupos selecionados.",
               "", "## Diagnóstico individual da versão final", "",
               "A auditoria apresenta para cada caso a pergunta, a resposta, a avaliação, a operação necessária e a mudança a verificar. A classificação principal abaixo conta cada ID uma vez.", "",
               "| Família principal | Casos | IDs |", "|---|---:|---|"]
    for family, n in Counter(x["familia"] for x in failures).most_common():
        report.append(f"| {family} | {n} | " + ", ".join(x["id"] for x in failures if x["familia"]==family) + " |")
    report += ["", "[Auditoria de cada falha final, com SQL e evidências](auditoria_falhas.csv) · [Falhas da rodada que isolou o CID](../reteste_dicionario/auditoria_falhas.csv) · [Falhas da rodada de ampliação](../reteste_cobertura_analitica/auditoria_falhas.csv) · [Falhas da rodada de normalização](../reteste_cid_final/auditoria_falhas.csv) · [Comparação por ID das 100 perguntas](comparacao_100.csv)", "",
               "## Protocolo", "",
               f"A amostra de 100 IDs tem SHA-256 `{hashlib.sha256(sample).hexdigest()}`. O banco tem SHA-256 `{db_hash}`. Cada uma das quatro novas rodadas executou as 100 perguntas em processos independentes com gpt-6-luna e esforço baixo. A geração recebeu a pergunta sem acesso à referência. As avaliações usaram o mesmo juiz, conferência de fidelidade e reconciliação das rodadas anteriores. As quatro execuções completas e seus pareceres foram preservados. Trata-se de uma amostra usada no desenvolvimento, com uma tentativa por pergunta e versão.",
               "", "[Tentativas finais](attempts/agent_datasus/) · [Notas do avaliador](scores/agent_datasus/) · [Alterações de produção avaliadas](implementacao.patch)", ""]
    report += ["## Conferência semântica e de execução", "",
               "GT159 recebeu Correct pelo valor zero. A SQL testou se o resultado de IS NOT NULL era nulo. Isso produz zero mesmo que existam AIHs sem valor. A conferência da versão seguinte incluiu uma base de teste com valores nulos, zero e positivos.",
               "", "Os SQLs de referência de GT068, GT081 e GT227 também excederam 2 GB em contraprovas locais de leitura com até 8 GB de área temporária autorizada. Isso confirma a necessidade de rever a deduplicação ou dimensionar a execução. Os tempos dessas sondagens não entram na avaliação do agente.",
               "", "[Contraprova de memória](contraprova_memoria.json) · [Conferência de Brasília e empates](contraprovas_df_empates.json)", ""]
    (OUT / "relatorio.md").write_text("\n".join(report))


if __name__ == "__main__":
    main()
