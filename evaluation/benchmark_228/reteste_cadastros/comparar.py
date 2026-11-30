"""Compare as classificações finais por ID e preserve o texto das duas rodadas."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASE = OUT.parent / "results"
SYSTEM = "agent_datasus"
TARGET = {
    "cadastros": {9, 15, 31, 32, 94, 95, 96, 97, 103},
    "filtros": {14, 55, 143, 154, 160, 179},
}
LABELS = {
    "Correct": "Correta", "Partially Correct": "Parcial", "Incorrect": "Incorreta",
    "Unanswered": "Sem resposta", "Execution Error": "Erro de execução",
}


def read(path):
    return json.loads(path.read_text())


def records():
    sample = OUT / "amostra.json"
    assert sample.read_bytes() == (BASE / sample.name).read_bytes()
    assert (OUT / "database.sha256").read_text().split()[0] == (BASE / "database.sha256").read_text().split()[0]
    items = read(sample)["items"]
    rows = []
    for item in items:
        key = item["id"]
        name = key + ".json"
        group = next((g for g, ids in TARGET.items() if int(key[2:]) in ids), "")
        row = dict(id=key, grupo=group, pergunta=item["question"])
        for phase, path in [("antes", BASE), ("depois", OUT)]:
            a = read(path / "attempts" / SYSTEM / name)
            j = read(path / "scores" / SYSTEM / name)
            assert a["question"] == item["question"] and a["id"] == j["id"] == key
            assert all(c.get("served_model") == "gpt-6-luna" for c in a["calls"] if c.get("http") == 200)
            row.update({phase: j["label"], f"resposta_{phase}": a["answer"], f"parecer_{phase}": j["reason"]})
        row["mesmo_texto"] = row["resposta_antes"] == row["resposta_depois"]
        rows.append(row)
    assert len(rows) == len({r["id"] for r in rows}) == 100
    return rows


def main():
    rows = records()
    with (OUT / "comparacao_100.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    pairs = Counter((r["antes"], r["depois"]) for r in rows)
    old = Counter(r["antes"] for r in rows)
    new = Counter(r["depois"] for r in rows)
    assert old["Unanswered"] == 69 and old["Correct"] == 18
    recovered = sorted(r["id"] for r in rows if (r["antes"], r["depois"]) == ("Unanswered", "Correct"))
    lost = sorted(r["id"] for r in rows if r["antes"] == "Correct" and r["depois"] != "Correct")
    text = [
        "# Reteste dos filtros e cadastros do agent_datasus", "",
        f"Das 69 perguntas antes sem resposta, {len(recovered)} receberam resposta integralmente correta. "
        f"Dos 18 acertos originais, {18-len(lost)} continuaram corretos. "
        f"A acurácia geral passou de 18/100 para {new['Correct']}/100.", "",
        "## Transições nas mesmas 100 perguntas", "",
        "| Antes / depois | " + " | ".join(LABELS.values()) + " | Total antes |",
        "|---|" + "---:|" * 6,
    ]
    for a, label in LABELS.items():
        text.append(f"| {label} | " + " | ".join(str(pairs[a, b]) for b in LABELS) + f" | {old[a]} |")
    text += ["| Total depois | " + " | ".join(str(new[b]) for b in LABELS) + " | 100 |",
             "", "## Casos de interesse", "",
             "Recusas convertidas em corretas — " + (", ".join(recovered) or "nenhuma") + ".",
             "", "Acertos originais que mudaram de classe — " + (", ".join(lost) or "nenhum") + ".", ""]
    for group in TARGET:
        rr = sorted([r for r in rows if r["grupo"] == group], key=lambda r: r["id"])
        text.append(f"**{group.capitalize()}** — " + ", ".join(r["id"] + " (" + LABELS[r["depois"]] + ")" for r in rr) + ".")
        text.append("")
    for r in rows:
        if r["id"] in lost:
            text += [f"**{r['id']}** — {r['pergunta']}", "", r["parecer_depois"], ""]
    text += ["## Leitura das transições", "",
        "GT139 também foi recuperada pelo filtro de categorias CID. O intervalo J12 a J18 retornou 11.591.052 internações por pneumonia. "
        "Esse caso estava fora do grupo inicial dos 15 alvos. Em GT179 o plano agrupou pela presença de raça/cor identificada e entregou uma taxa global de 4,31%. "
        "A referência exigia uma taxa para cada categoria de raça/cor.", "",
        "Em GT072 a pergunta usa o singular “total” para residentes no Maranhão e no Rio Grande do Sul. O novo plano retornou a soma correta de 21.272.224. "
        "A referência congelada requer os dois valores por UF, apresentados separadamente na primeira execução. "
        "Em GT101 a versão inicial agrupou por dias e ordenou em ordem decrescente, obtendo o máximo de 364 dias. O novo planejamento recusou a operação.", ""]
    identical_changes = [r for r in rows if r["mesmo_texto"] and r["antes"] != r["depois"]]
    if identical_changes:
        text += ["Classificações diferentes apesar de texto idêntico nas duas rodadas — " +
                 ", ".join(r["id"] + " (" + LABELS[r["antes"]] + " → " + LABELS[r["depois"]] + ")" for r in identical_changes) + ".", ""]
    text += ["## Método", "",
        "Amostra idêntica à original, com 100 IDs únicos e SHA-256 " + hashlib.sha256((OUT/"amostra.json").read_bytes()).hexdigest() + ". "
        "O SHA-256 do DuckDB coincide com o da rodada original. Uma execução nova por pergunta, conversa e processo independentes, "
        "gpt-6-luna com esforço baixo. Foram usadas quatro sessões paralelas do agent_datasus. Na primeira rodada as quatro sessões paralelas eram uma de cada agente. "
        "Os agentes receberam somente a pergunta e um identificador opaco. O juiz cego utilizou a mesma rubrica, com reexecução do SQL, conferência de fidelidade e reconciliação das divergências previstas no protocolo.",
        "", "A cobertura conta respostas corretas, parciais e incorretas. A acurácia geral considera as 100 perguntas. "
        "A amostra foi usada no diagnóstico que orientou o desenvolvimento. A variação entre execuções do planejador e do juiz pode contribuir para as transições.",
        "", "[Comparação pareada com respostas e justificativas](comparacao_100.csv) · [Execuções](attempts/agent_datasus/) · [Avaliações](scores/agent_datasus/) · [Mudanças de produção avaliadas](implementacao.patch)", ""]
    (OUT / "relatorio.md").write_text("\n".join(text))


if __name__ == "__main__":
    main()
