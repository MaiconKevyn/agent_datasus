"""Aplica a errata mantendo a ordem e o texto das 100 perguntas congeladas."""
import sys
from pathlib import Path
out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parent))
from common import dump, read
from referencia_brasilia import corrigir_referencia

if __name__ == "__main__":
    items = read(out.parent / "results/ground_truth_revisado.json")
    corrigir_referencia(items)
    revised = next(i for i in items if i["id"] == "GT051")
    sample = read(out.parent / "reteste_operacoes_validado/amostra.json")
    question = next(i for i in sample["items"] if i["id"] == revised["id"])
    assert question["question"] == revised["question"]
    question.update(sql=revised["sql"], expected=revised["expected"])
    dump(out/"ground_truth_revisado.json", items)
    dump(out/"amostra.json", sample)
