import re

from models import Fragment


def validate_question(question: str) -> None:
    if not question.strip():
        raise ValueError("Введите вопрос")


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"\w+(?:-\w+)*", text.lower()))


def calculate_score(question: str, fragment_text: str) -> int:
    return len(tokenize(question) & tokenize(fragment_text))


def search(question: str, fragments: list[Fragment]) -> list[Fragment]:
    validate_question(question)
    matches = []
    for fragment in fragments:
        score = calculate_score(question, fragment.text)
        if score > 0:
            matches.append((score, fragment))

    matches.sort(key=lambda pair: pair[0], reverse=True)
    return [fragment for score, fragment in matches[:3]]
