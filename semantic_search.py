import math
from collections.abc import Callable

from models import Fragment
from search import validate_question


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Векторы должны быть одинаковой размерности")

    length_a = math.hypot(*a)
    length_b = math.hypot(*b)
    if length_a == 0 or length_b == 0:
        raise ValueError("Для нулевого вектора косинусное сходство не определено")

    return math.fsum((x / length_a) * (y / length_b) for x, y in zip(a, b))


def rank_fragments(
    question_vector: list[float],
    candidates: list[tuple[Fragment, list[float]]],
) -> list[Fragment]:
    ranked = sorted(
        candidates,
        key=lambda pair: cosine_similarity(question_vector, pair[1]),
        reverse=True,
    )
    return [fragment for fragment, _ in ranked[:3]]


class SemanticIndex:
    def __init__(self, fragments: list[Fragment], encode: Callable[[str], list[float]]):
        self.encode = encode
        self.candidates = [
            (fragment, encode("passage: " + fragment.text)) for fragment in fragments
        ]

    def search(self, question: str) -> list[Fragment]:
        validate_question(question)
        return rank_fragments(self.encode("query: " + question), self.candidates)
