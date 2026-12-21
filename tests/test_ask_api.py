import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from answers import Evidence
from loader import load_geodesy_documents
from main import create_app
from ollama_generator import OLLAMA_CHAT, OllamaGenerator


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("LOCAL_AI_E5_DIR", raising=False)
    monkeypatch.delenv("LOCAL_AI_OLLAMA_MODEL", raising=False)
    return TestClient(create_app())


@pytest.mark.parametrize(
    ("question", "file_name", "number"),
    [
        ("Кто указан исполнителем топографической съёмки ГП-042?", "Лесной.txt", 2),
        (
            "Какой плановый срок сдачи топографического плана объекта «Южный»?",
            "Южный.txt",
            4,
        ),
        ("Кто работал на Лесном?", "Лесной.txt", 2),
        (
            "На каком этапе был топографический план участка «Южный» 18 декабря 2026 года?",
            "Южный.txt",
            3,
        ),
    ],
)
def test_ask_answers_with_exact_source(client, question, file_name, number):
    response = client.post("/ask", json={"question": question})
    data = response.json()
    assert response.status_code == 200
    assert data["status"] == "answered"
    (cited,) = data["citations"]
    assert (cited["file_name"], cited["number"]) == (file_name, number)
    text = next(
        f.text
        for f in load_geodesy_documents()
        if (f.file_name, f.number) == (file_name, number)
    )
    assert data["answer"] == cited["quote"]
    assert cited["quote"] in text
    assert "АРХИВ" not in data["answer"]


def test_wrong_site_deadline_is_not_an_answer(client):
    response = client.post(
        "/ask",
        json={
            "question": "Какой плановый срок сдачи топографического плана объекта «Лесной»?"
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "no_answer"
    assert response.json()["citations"] == []


def test_blank_is_422(client):
    response = client.post("/ask", json={"question": "  "})
    assert response.status_code == 422
    assert response.json()["detail"] == "Введите вопрос"


def test_retrieval_error_is_503():
    def failed():
        raise OSError("архив недоступен")

    response = TestClient(create_app(failed)).post("/ask", json={"question": "Кто?"})
    assert response.status_code == 503
    assert "Повторите запрос" in response.json()["detail"]


def test_ollama_transport_keeps_content_local_and_reuses_verified_quote(monkeypatch):
    def pretend_local_ollama(self, request, timeout):
        assert request.full_url == OLLAMA_CHAT
        assert timeout == 25
        payload = json.loads(request.data)
        assert not payload["stream"]
        assert payload["model"] == "local-test"
        assert payload["format"]["additionalProperties"] is False
        data = json.loads(payload["messages"][1]["content"])
        assert data["fragments"] and data["verified_candidates"][0]["id"] == 0
        return BytesIO(
            json.dumps({"message": {"content": json.dumps({"selection": 0})}}).encode()
        )

    monkeypatch.setattr("urllib.request.OpenerDirector.open", pretend_local_ollama)
    generator = OllamaGenerator("local-test")
    fragment = load_geodesy_documents()[1]
    expected = Evidence(fragment.file_name, fragment.number, "Проверенная цитата.")
    assert generator("Кто работал на Лесном?", (fragment,), (expected,)) == expected


def test_unavailable_model_keeps_search_result(monkeypatch):
    monkeypatch.delenv("LOCAL_AI_E5_DIR", raising=False)
    monkeypatch.setenv("LOCAL_AI_OLLAMA_MODEL", "missing")

    def offline(*_args, **_kwargs):
        raise TimeoutError

    monkeypatch.setattr("urllib.request.OpenerDirector.open", offline)
    response = TestClient(create_app()).post(
        "/ask", json={"question": "Кто работал на Лесном?"}
    )
    data = response.json()
    assert response.status_code == 200
    assert data["status"] == "search_only"
    assert data["answer"] is None
    assert data["citations"][0]["file_name"] == "Лесной.txt"
