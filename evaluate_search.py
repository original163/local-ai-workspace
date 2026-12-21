"""Compare both retrieval methods on the five geodesy questions."""

import re
from functools import partial
from pathlib import Path
from statistics import median
from time import perf_counter
from timeit import repeat

from loader import load_geodesy_documents
from search import search
from semantic_search import SemanticIndex

ROOT = Path(__file__).resolve().parent


def benchmark():
    from local_e5 import LocalE5

    fragments = load_geodesy_documents()
    sheet = (ROOT / "examples/geodesy/questions.md").read_text(encoding="utf-8")
    questions = re.findall(r"^\*\*(.+?)\*\*$", sheet, re.MULTILINE)
    if len(questions) != 5 or len(fragments) != 8:
        raise ValueError("Для сравнения нужны 5 вопросов и 8 фрагментов")

    start = perf_counter()
    model = LocalE5()
    loaded = perf_counter()
    index = SemanticIndex(fragments, model)
    print(f"Модель: {loaded - start:.3f} с, индекс: {perf_counter() - loaded:.3f} с")

    def keywords(question):
        return search(question, fragments)

    for number, question in enumerate(questions, 1):
        for name, method in [("Слова", keywords), ("E5", index.search)]:
            results = method(question)
            timings = repeat(partial(method, question), repeat=11, number=10)
            ms = median(timings) * 1000 / 10
            sources = [f"{f.file_name} №{f.number}" for f in results]
            print(f"Q{number} {name} {ms:.3f} мс", *sources)


if __name__ == "__main__":
    benchmark()
