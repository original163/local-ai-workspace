from dataclasses import replace

import pytest

from answers import Evidence, SearchFailed, answer_question
from loader import load_geodesy_documents

FRAGMENTS = load_geodesy_documents()


def sources(_question):
    # Моделируем выдачу, в которой на первом месте срок другого объекта.
    return [FRAGMENTS[i] for i in (7, 1, 6)]


@pytest.mark.parametrize(
    ("question", "file_name", "number", "needle"),
    [
        (
            "Кто указан исполнителем топографической съёмки ГП-042?",
            "Лесной.txt",
            2,
            "И. Волков",
        ),
        (
            "Какой плановый срок сдачи топографического плана объекта «Южный»?",
            "Южный.txt",
            4,
            "25 декабря 2026 года",
        ),
        ("Кто работал на Лесном?", "Лесной.txt", 2, "И. Волков"),
        (
            "На каком этапе был топографический план участка «Южный» 18 декабря 2026 года?",
            "Южный.txt",
            3,
            "на согласовании инженерных сетей",
        ),
    ],
)
def test_supported_questions(question, file_name, number, needle):
    def generate(_, candidates, eligible):
        if number == 3:
            assert any("АРХИВ" in fragment.text for fragment in candidates)
        return eligible[0]

    result = answer_question(question, sources, generate)
    assert result.status == "answered"
    citation = result.citations[0]
    assert (citation.file_name, citation.number) == (file_name, number)
    assert needle in result.answer
    assert "АРХИВ" not in result.answer
    original = next(
        f for f in FRAGMENTS if (f.file_name, f.number) == (file_name, number)
    )
    assert citation.quote in original.text


@pytest.mark.parametrize(
    "question",
    [
        "Какой плановый срок сдачи топографического плана объекта «Лесной»?",
        "Когда фактически сдали топографический план объекта «Южный»?",
        "Кто был руководителем на Лесном?",
        "На каком этапе был топографический план участка «Южный» 19 декабря 2026 года?",
        "Кто работал на Лесном и Южном?",
    ],
)
def test_no_answer_without_matching_evidence(question):
    def must_not_generate(*_):
        pytest.fail("генератор не должен додумывать отсутствующие сведения")

    result = answer_question(question, sources, must_not_generate)
    assert result.status == "no_answer"
    assert result.citations == ()
    assert "25 декабря" not in result.answer


@pytest.mark.parametrize(
    "mutate",
    [
        lambda evidence: replace(evidence, number=99),
        lambda evidence: replace(evidence, quote="Выдуманная цитата."),
        lambda _: Evidence(
            "Южный.txt", 4, FRAGMENTS[7].text.splitlines()[1].split(". ")[0] + "."
        ),
    ],
)
def test_rejects_bad_model_citations(mutate):
    result = answer_question(
        "Кто работал на Лесном?", sources, lambda _, __, eligible: mutate(eligible[0])
    )
    assert result.status == "no_answer"
    assert result.citations == ()


def test_blank_is_rejected_before_search():
    with pytest.raises(ValueError, match="Введите вопрос"):
        answer_question("   ", lambda _: pytest.fail("вызван поиск"))


def test_model_failure_returns_excerpts():
    def unavailable(*_):
        from answers import ModelUnavailable

        raise ModelUnavailable

    result = answer_question("Кто работал на Лесном?", sources, unavailable)
    assert result.status == "search_only"
    assert result.answer is None
    assert result.citations[0].file_name == "Лесной.txt"


def test_search_failure_is_not_no_answer():
    def failed(_):
        raise OSError("сбой чтения")

    with pytest.raises(SearchFailed):
        answer_question("Кто работал на Лесном?", failed)


def test_rejects_deadline_for_a_different_site_even_in_the_right_section():
    forest = FRAGMENTS[3]
    transplanted = replace(
        forest,
        text=forest.text.splitlines()[0] + "\n" + FRAGMENTS[7].text.splitlines()[1],
    )
    result = answer_question(
        "Какой плановый срок сдачи топографического плана объекта «Лесной»?",
        lambda _: [transplanted],
        archive=FRAGMENTS,
    )
    assert result.status == "no_answer"
    assert result.citations == ()
