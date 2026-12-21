"""Conservative source-grounded answers for the sample survey archive."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

from models import Fragment
from search import validate_question

NO_ANSWER = "В документах нет подтверждённого ответа."
HEADER = re.compile(r"^(ГП-\d+)\s*·\s*([^·]+?)\s*·")
DATE = re.compile(
    r"\b\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|"
    r"августа|сентября|октября|ноября|декабря)\s+\d{4}\s+года\b"
)
SENTENCE_BOUNDARY = re.compile(r"(?<!\b[А-ЯA-Z])[.!?](?=\s|$)")


@dataclass(frozen=True)
class Evidence:
    file_name: str
    number: int
    quote: str


@dataclass(frozen=True)
class Answer:
    status: Literal["answered", "no_answer", "search_only"]
    answer: str | None = None
    citations: tuple[Evidence, ...] = ()
    message: str | None = None


class ModelUnavailable(RuntimeError):
    """The configured model cannot provide a usable response."""


class SearchFailed(RuntimeError):
    """The archive or retrieval backend is unavailable."""


Retriever = Callable[[str], Sequence[Fragment]]
Generator = Callable[[str, Sequence[Fragment], Sequence[Evidence]], Evidence | None]


def _normalize(text: str) -> str:
    return " ".join(
        text.lower().replace("ё", "е").translate(str.maketrans("‑–—", "---")).split()
    )


def _site(text: str) -> tuple[str, str] | None:
    header = HEADER.match(text)
    return (header[1].lower(), header[2].strip().lower()) if header else None


def _mentions_site(question: str, site: tuple[str, str]) -> bool:
    code, name = site
    if re.search(rf"(?<!\w){re.escape(code)}(?!\w)", question):
        return True
    if name.endswith(("ой", "ый", "ий")):
        stem = re.escape(name[:-2])
        return bool(
            re.search(rf"(?<!\w){stem}(?:ой|ый|ий|ого|ому|ом|ым|им)(?!\w)", question)
        )
    return bool(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", question))


def _intent(question: str) -> str | None:
    if re.search(r"\b(?:фактически|фактическ\w*|сдали|передали)\b", question):
        return None
    if "срок" in question and "сдач" in question and "план" in question:
        return "deadline"
    if (
        re.search(r"\b(?:этап\w*|стади\w*|статус\w*)\b", question)
        and "план" in question
    ):
        return "status"
    if re.search(r"\bкто\b", question) and re.search(
        r"\b(?:исполнител\w*|работал\w*|снимал\w*)\b", question
    ):
        return "performer"
    return None


def _sentences(text: str):
    body = text.partition("\n")[2]
    start = 0
    for end in SENTENCE_BOUNDARY.finditer(body):
        yield body[start : end.end()].strip()
        start = end.end()
    if tail := body[start:].strip():
        yield tail


def _matches_fact(sentence: str, intent: str, requested_dates: set[str]) -> bool:
    quote = _normalize(sentence)
    if intent == "deadline":
        matched = quote.startswith("плановый срок сдачи топографического плана ")
    elif intent == "performer":
        matched = quote.startswith("исполнитель топографической съемки ")
    else:
        matched = (
            quote.startswith("на ")
            and "топографический план" in quote
            and "находится на" in quote
        )
    return matched and (
        not requested_dates or requested_dates == set(DATE.findall(quote))
    )


def _eligible(
    question: str, candidates: Sequence[Fragment], archive: Sequence[Fragment] | None
) -> tuple[Evidence, ...]:
    normalized = _normalize(question)
    intent = _intent(normalized)
    if intent is None:
        return ()
    known_sites = {
        site
        for fragment in (archive if archive is not None else candidates)
        if (site := _site(fragment.text)) is not None
    }
    sites = {site for site in known_sites if _mentions_site(normalized, site)}
    if len(sites) != 1:
        return ()
    site = next(iter(sites))
    requested_dates = set(DATE.findall(normalized))
    verified = {
        Evidence(fragment.file_name, fragment.number, quote)
        for fragment in candidates
        if _site(fragment.text) == site
        for quote in _sentences(fragment.text)
        if _matches_fact(quote, intent, requested_dates)
        and _mentions_site(_normalize(quote), site)
        and not any(
            other != site and _mentions_site(_normalize(quote), other)
            for other in known_sites
        )
    }
    # Conflicting or duplicate records with different wording need manual review.
    if len({item.quote for item in verified}) != 1:
        return ()
    return tuple(sorted(verified, key=lambda item: (item.file_name, item.number)))


def extractive_answer(
    _question: str, _candidates: Sequence[Fragment], verified: Sequence[Evidence]
) -> Evidence | None:
    return verified[0] if verified else None


def answer_question(
    question: str,
    retrieve: Retriever,
    generate: Generator = extractive_answer,
    *,
    archive: Sequence[Fragment] | None = None,
) -> Answer:
    validate_question(question)
    question = question.strip()
    try:
        candidates = tuple(retrieve(question))
    except (OSError, ValueError, RuntimeError) as error:
        raise SearchFailed("Не удалось выполнить поиск. Повторите запрос.") from error
    verified = _eligible(question, candidates, archive)
    if not verified:
        return Answer("no_answer", message=NO_ANSWER, answer=NO_ANSWER)
    try:
        evidence = generate(question, candidates, verified)
    except ModelUnavailable:
        return Answer(
            "search_only",
            citations=verified,
            message="Локальная модель недоступна. Ниже — проверенные выдержки из поиска.",
        )
    # A model cannot introduce alternative wording, a different object, or an
    # invented source. Only an exact, pre-verified quote can reach the client.
    if evidence not in verified:
        return Answer("no_answer", message=NO_ANSWER, answer=NO_ANSWER)
    assert evidence is not None
    return Answer("answered", answer=evidence.quote, citations=(evidence,))
