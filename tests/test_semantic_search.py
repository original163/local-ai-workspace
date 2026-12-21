import pytest

from models import Fragment
from semantic_search import cosine_similarity, rank_fragments


@pytest.mark.parametrize(
    "a, b, expected",
    [
        ([1, 0], [5, 0], 1.0),
        ([1, 0], [0, 5], 0.0),
        ([1, 0], [-1, 0], -1.0),
        ([1, 0], [3, 3], 0.7071067812),
    ],
)
def test_cosine_similarity(a, b, expected):
    assert cosine_similarity(a, b) == pytest.approx(expected)


def test_cosine_similarity_rejects_zero_vector():
    with pytest.raises(ValueError, match="нулевого"):
        cosine_similarity([0, 0], [1, 0])


def test_cosine_similarity_rejects_different_dimensions():
    with pytest.raises(ValueError, match="размерности"):
        cosine_similarity([1, 2], [1, 2, 3])


def test_rank_fragments_returns_top_three_with_original_sources():
    best = Fragment("Лесной.txt", 2, "Исполнитель — И. Волков.")
    second = Fragment("Южный.txt", 2, "Исполнитель — Е. Соколова.")
    third = Fragment("Лесной.txt", 3, "Идёт камеральная обработка.")
    last = Fragment("Южный.txt", 4, "Передача заказчику.")
    candidates = [
        (last, [-1, 0]),
        (third, [0, 5]),
        (second, [3, 3]),
        (best, [1, 0]),
    ]

    assert rank_fragments([1, 0], candidates) == [best, second, third]


def test_rank_fragments_preserves_input_order_for_equal_scores():
    first = Fragment("Южный.txt", 3, "Состояние работ")
    second = Fragment("Лесной.txt", 3, "Состояние работ")

    assert rank_fragments([0, 1], [(first, [0, 1]), (second, [0, 5])]) == [
        first,
        second,
    ]


def test_rank_fragments_orders_negative_scores_without_a_cutoff():
    first = Fragment("Лесной.txt", 1, "Границы работ")
    second = Fragment("Южный.txt", 2, "Полевая бригада")

    assert rank_fragments([1, 0], [(second, [-1, 0]), (first, [-1, 1])]) == [
        first,
        second,
    ]


def test_rank_fragments_returns_empty_list_for_empty_input():
    assert rank_fragments([1, 0], []) == []


def test_semantic_index_encodes_passages_once_and_questions_separately():
    from semantic_search import SemanticIndex

    calls = []

    def encode(text):
        calls.append(text)
        return [1, 0] if "срок" in text else [0, 1]

    a = Fragment("Лесной.txt", 2, "бригада")
    b = Fragment("Южный.txt", 4, "срок")
    index = SemanticIndex([a, b], encode)
    assert index.search("срок?") == [b, a]
    assert index.search("бригада?") == [a, b]
    with pytest.raises(ValueError):
        index.search("  ")
    assert calls == [
        "passage: бригада",
        "passage: срок",
        "query: срок?",
        "query: бригада?",
    ]


def test_local_e5_preserves_source_for_paraphrased_question():
    from loader import load_geodesy_documents
    from local_e5 import MODEL_DIR, LocalE5
    from semantic_search import SemanticIndex

    if not (MODEL_DIR / "model.onnx").exists():
        pytest.skip("Локальная модель не загружена")
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")
    index = SemanticIndex(load_geodesy_documents(), LocalE5())
    assert len(index.candidates) == 8
    assert all(len(vector) == 384 for _, vector in index.candidates)
    best = index.search("Кто работал на Лесном?")[0]
    assert (best.file_name, best.number) == ("Лесной.txt", 2)
    assert "И. Волков" in best.text
