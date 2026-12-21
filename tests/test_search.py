import pytest

from models import Fragment
from search import calculate_score, search, tokenize, validate_question


@pytest.mark.parametrize("question", ["", "   "])
def test_validate_question_rejects_blank_input(question):
    with pytest.raises(ValueError, match="^Введите вопрос$"):
        validate_question(question)


def test_tokenize_normalizes_words_and_preserves_project_code():
    text = "Съёмка, съёмка «Лесной» — ГП-042?"

    assert tokenize(text) == {"съёмка", "лесной", "гп-042"}


@pytest.mark.parametrize(
    "question, fragment_text, expected_score",
    [
        ("срок сдачи", "Плановый срок сдачи", 2),
        ("срок сдачи", "Срок выполнения", 1),
        ("срок сдачи", "Полевая бригада", 0),
        ("срок", "Срок срок срок", 1),
    ],
)
def test_calculate_score_counts_unique_matches(question, fragment_text, expected_score):
    assert calculate_score(question, fragment_text) == expected_score


def test_search_returns_top_three_original_fragments_in_stable_order():
    first = Fragment("Южный.txt", 4, "Срок сдачи.")
    second = Fragment("Лесной.txt", 1, "Плановый срок.")
    weak = Fragment("Лесной.txt", 2, "Срок выполнения.")
    best = Fragment("Южный.txt", 3, "Плановый срок сдачи — 25 декабря.")

    results = search("плановый срок сдачи", [weak, first, second, best])

    assert results == [best, first, second]


def test_search_excludes_fragments_without_matches():
    match = Fragment("Южный.txt", 4, "Срок сдачи.")
    unrelated = Fragment("Лесной.txt", 2, "Полевая бригада.")

    assert search("срок", [unrelated, match]) == [match]
    assert search("масштаб", [unrelated, match]) == []


def test_search_validates_question_even_without_fragments():
    with pytest.raises(ValueError, match="^Введите вопрос$"):
        search("   ", [])
