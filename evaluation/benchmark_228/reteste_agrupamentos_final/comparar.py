"""Compara por ID as três rodadas do agent_datasus e confere os três resultados solicitados."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
RUNS = {"original": OUT.parent / "results", "cadastros": OUT.parent / "reteste_cadastros", "atual": OUT}
AGENT = "agent_datasus"
TARGETS = {"GT072", "GT101", "GT179"}
LABELS = {"Correct": "Corretas", "Partially Correct": "Parciais", "Incorrect": "Incorretas",
          "Unanswered": "Sem resposta", "Execution Error": "Erros de execução"}


def load(path):
    return json.loads(path.read_text())


def read_run(folder, item):
    name = item["id"] + ".json"
    attempt = load(folder / "attempts" / AGENT / name)
    score = load(folder / "scores" / AGENT / name)
    assert attempt["id"] == score["id"] == item["id"] and attempt["question"] == item["question"]
    for call in attempt["calls"] or []:
        assert call["model"] == "gpt-6-luna"
        if call.get("http") == 200:
            assert call["served_model"] == "gpt-6-luna"
    return attempt, score


def target_check(item, attempt):
    """Compare pairs independent of row order. Reference rates have two decimal places."""
    rows = attempt.get("rows") or []
    expected = item["expected"]["rows"]
    text = attempt["answer"]
    if item["id"] == "GT101":
        target = expected[0][0]
        return rows == expected and str(target) in text
    rate = item["id"] == "GT179"
    if not all(len(row) == 2 and isinstance(row[1], (int, float)) for row in rows):
        return False
    observed = sorted((k, round(v, 2) if rate else v) for k, v in rows)
    if observed != sorted(tuple(row) for row in expected):
        return False
    for label, number in expected:
        value = f"{number:.2f}".replace(".", ",") if rate else f"{number:,}".replace(",", ".")
        if not any(label in line and value in line for line in text.splitlines()):
            return False
    return True


def main():
    sample = (OUT / "amostra.json").read_bytes()
    items = json.loads(sample)["items"]
    ids = {item["id"] for item in items}
    assert len(ids) == len(items) == 100
    db_hash = (OUT / "database.sha256").read_text().split()[0]
    for folder in RUNS.values():
        assert (folder / "amostra.json").read_bytes() == sample
        assert (folder / "database.sha256").read_text().split()[0] == db_hash
        for phase in ["attempts", "scores"]:
            assert {p.stem for p in (folder / phase / AGENT).glob("*.json")} == ids
    rows, checks, answers = [], {}, {}
    for item in items:
        key = item["id"]
        row = dict(id=key, pergunta=item["question"])
        for phase, folder in RUNS.items():
            attempt, score = read_run(folder, item)
            row[phase] = score["label"]
            row["resposta_" + phase] = attempt["answer"]
            row["parecer_" + phase] = score["reason"]
        row["coorte"] = ("18 originais" if row["original"] == "Correct" else
                         "15 recuperadas" if row["original"] == "Unanswered" and row["cadastros"] == "Correct" else "")
        if key in TARGETS:
            checks[key] = target_check(item, attempt)
            answers[key] = attempt["answer"]
        row["checagem_referencia_e_texto"] = checks.get(key, "")
        rows.append(row)
    with (OUT / "comparacao_100.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    counts = {phase: Counter(r[phase] for r in rows) for phase in RUNS}
    report = ["# Reteste de agrupamentos e permanência máxima", "", "## Coortes acompanhadas", "",
              "| Grupo | Corretas na rodada atual | IDs que perderam o acerto |", "|---|---:|---|"]
    for cohort, n in (("18 originais", 18), ("15 recuperadas", 15)):
        group = [r for r in rows if r["coorte"] == cohort]
        assert len(group) == n
        missed = sorted(r["id"] + " (" + r["atual"] + ")" for r in group if r["atual"] != "Correct")
        report.append(f"| {cohort} | {n-len(missed)}/{n} | {', '.join(missed) or 'Nenhum'} |")
    report += ["", "## Verificação dos três casos", ""]
    for row in sorted((r for r in rows if r["id"] in TARGETS), key=lambda r: r["id"]):
        k = row["id"]
        report += [f"**{k}** — {row['pergunta']}", "",
                   f"Classificação anterior: {row['cadastros']}. Atual: {row['atual']}. "
                   + ("Valores, rótulos e texto conferidos com a referência." if checks[k] else
                      "A checagem dos valores, rótulos e texto identificou divergência."), "",
                   *(f"> {ln}" for ln in answers[k].splitlines()), ""]
    report += ["## Resultado das 100 perguntas", "", "| Resultado | Original | Após cadastros | Atual |", "|---|---:|---:|---:|"]
    for label, title in LABELS.items():
        report.append("| " + title + " | " + " | ".join(str(counts[phase][label]) for phase in RUNS) + " |")
    lost = [row for row in rows if row["coorte"] and row["atual"] != "Correct"]
    if lost:
        report += ["", "## Casos das duas coortes sem acerto integral", ""]
        for row in lost:
            previous = "original" if row["coorte"] == "18 originais" else "cadastros"
            same = row["resposta_" + previous] == row["resposta_atual"]
            report += [f"**{row['id']}** — {row['pergunta']}", "",
                       f"Classe anterior: Correct. Atual: {row['atual']}. " +
                       ("O texto entregue é idêntico ao que recebeu acerto anteriormente." if same else
                        "O texto entregue mudou em relação à rodada em que a pergunta recebeu acerto."),
                       "", row["parecer_atual"], ""]
    report += ["", "## Rodada intermediária", "",
               "Na [primeira tentativa de correção](../reteste_agrupamentos/relatorio.md), o máximo e as taxas por categoria já foram recuperados. O planejador ainda podia devolver somente a soma das UFs. A versão final também trata a contagem simples de AIHs no plano, gerando o detalhamento e o total quando há múltiplas UFs selecionadas. O teste final repetiu as 100 perguntas desde o início.", ""]
    report += ["", "## Método", "",
               "As coortes foram determinadas pelas classificações das duas rodadas anteriores. Cada pergunta teve uma nova execução em processo e conversa independentes. O benchmark manteve gpt-6-luna, esforço baixo, quatro sessões paralelas, referência e rubrica congeladas. A classificação inclui a revisão de fidelidade e a reconciliação do protocolo original. A conferência adicional dos três casos compara a tabela e a resposta exibida, insensível à ordem das linhas e com arredondamento de taxas a duas casas decimais.",
               "", f"SHA-256 da amostra: `{hashlib.sha256(sample).hexdigest()}`. SHA-256 do banco: `{db_hash}`. Os arquivos coincidem nas três rodadas. A amostra orientou o desenvolvimento e cada pergunta foi avaliada uma vez nesta rodada.",
               "", "[Comparação das 100 perguntas](comparacao_100.csv) · [Execuções](attempts/agent_datasus/) · [Avaliações](scores/agent_datasus/) · [Versão avaliada em relação ao commit de base](implementacao.patch)", ""]
    (OUT / "relatorio.md").write_text("\n".join(report))


if __name__ == "__main__":
    main()
