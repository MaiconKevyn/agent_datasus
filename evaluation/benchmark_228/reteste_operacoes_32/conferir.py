"""Conferência posterior ao benchmark. Este módulo não é carregado pelo agente."""
import csv
import json
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "reteste_catalogo_32_validado"
TARGETS = {"GT122", "GT223", "GT229", "GT234"}


def read(file):
    return json.loads(file.read_text())


def record(folder, stage, key):
    return read(folder / stage / "agent_datasus" / f"{key}.json")


def number(v):
    raw = f"{v:,}" if isinstance(v, int) else f"{v:,.2f}"
    return raw.translate(str.maketrans(".,", ",."))


def check_values(key, a, expected):
    """Confere os campos pedidos na resposta pública e no resultado estruturado."""
    lines = a["answer"].splitlines()
    native = [dict(zip(a["columns"], row)) for row in a["rows"] or []]
    result = {"linhas_referencia": len(expected), "linhas_sql": len(native)}
    if not native:
        return dict(result, sql=False, texto=False)

    if key == "GT024":
        ref = Counter(map(tuple, expected))
        sql = Counter((r["cnes"], r["aihs"]) for r in native) == ref
        text_rows = [r.split("\t") for r in lines[1:] if "\t" in r]
        text = Counter((r[1], int(r[2].replace(".", ""))) for r in text_rows) == ref
    elif key == "GT122":
        sql = [(r["procedimento"], r["vinculos"], round(r["percentual_acumulado"], 2))
               for r in native] == list(map(tuple, expected))
        text = [line.split("\t")[-3:] for line in lines[1:] if "\t" in line] == [
            [name, number(n), number(float(pct))] for name, n, pct in expected]
    elif key == "GT223":
        sql = [[r["quantil"], r["municipios"], r["aihs"], r["populacao"], round(r["taxa"], 2)]
               for r in native] == expected
        text = [line.split("\t") for line in lines[1:] if "\t" in line] == [
            [number(q), number(c), number(n), number(pop), number(float(rate))]
            for q, c, n, pop, rate in expected]
    elif key == "GT229":
        sql = [[r["uf_res"], r["uf_hosp"], r["aihs"]] for r in native] == expected
        text = len(lines) == len(expected) and all(
            f"UF de residência: {src}" in line and f"UF do hospital: {dest}" in line
            and f"Internações (AIHs): {number(n)}." in line
            for line, (src, dest, n) in zip(lines, expected))
        result["cobertura_parcial_informada"] = any("2025" in s and "parcial" in s for s in a["context"])
    elif key == "GT234":
        sql = [[r["capitulo_cid"], r["aihs"]] for r in native] == [r[:2] for r in expected]
        text = len(lines) == len(expected) and all(
            name in line and f"Internações (AIHs): {number(n)}" in line
            for line, (name, n, _) in zip(lines, expected))
    return dict(result, sql=sql, texto=text)


def main():
    sample = ROOT / "amostra.json"
    assert sample.read_bytes() == (BASE / sample.name).read_bytes()
    items = read(sample)["items"]
    keys = {r["id"] for r in items}
    assert len(keys) == len(items) == 32
    assert read(BASE / "resumo.json")["conferencia_GT024"]["resultado_e_texto_integrais"]
    for d in (BASE, ROOT):
        for stage in ("attempts", "scores"):
            assert {f.stem for f in (d / stage / "agent_datasus").glob("*.json")} == keys
    code = ROOT.parents[2]
    with tarfile.open(ROOT / "datasus-avaliado.tar.gz") as tar:
        assert all(tar.extractfile(m).read() == (code / m.name).read_bytes() for m in tar.getmembers())
    detail = {}
    rows = []
    for item in items:
        k = item["id"]
        old = record(BASE, "scores", k)["label"]
        before = old == "Correct" or k == "GT024"
        assert before == (k not in TARGETS)
        a = record(ROOT, "attempts", k)
        s = record(ROOT, "scores", k)
        assert a["question"] == item["question"] == record(BASE, "attempts", k)["question"]
        assert a["calls"] and all(c["model"] == "gpt-6-luna" and (c.get("http") != 200 or
                                 c["served_model"] == c["model"]) for c in a["calls"])
        after = s["label"] == "Correct"
        if k in TARGETS | {"GT024"}:
            check = check_values(k, a, item["expected"]["rows"])
            detail[k] = check
            after = check["sql"] and check["texto"] and check.get("cobertura_parcial_informada", True)
        rows.append(dict(id=k, pergunta=item["question"], antes_avaliador=old, antes_conferido=before,
                         depois_avaliador=s["label"], depois_conferido=after, sql_executado=a["executed"],
                         equivalencia_resultado=s["result_accuracy"], semantica_sql=s["sql_semantic"],
                         parecer=s["reason"]))
    with (ROOT / "comparacao_32.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
    summary = dict(antes_avaliador=Counter(r["antes_avaliador"] for r in rows),
                   depois_avaliador=Counter(r["depois_avaliador"] for r in rows),
                   corretas=sum(r["depois_conferido"] for r in rows),
                   recuperadas=[r["id"] for r in rows if not r["antes_conferido"] and r["depois_conferido"]],
                   preservados=sum(r["antes_conferido"] and r["depois_conferido"] for r in rows),
                   regressoes=[r["id"] for r in rows if r["antes_conferido"] and not r["depois_conferido"]],
                   sql_executados=sum(bool(r["sql_executado"]) for r in rows),
                   verificacao_direta=detail,
                   controles={k:v["confere"] for k,v in read(ROOT/"controles/verificacao.json").items()})
    payload = json.dumps(summary, ensure_ascii=False, indent=2)
    (ROOT / "resumo.json").write_text(payload + "\n")
    print(payload)


if __name__ == "__main__":
    main()
