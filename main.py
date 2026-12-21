import os
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from answers import Answer, SearchFailed, answer_question, extractive_answer
from loader import load_geodesy_documents
from local_e5 import LocalE5
from ollama_generator import OllamaGenerator
from search import search
from semantic_search import SemanticIndex


class QuestionRequest(BaseModel):
    question: str = Field(max_length=1000)


def build_answerer() -> Callable[[str], Answer]:
    archive = load_geodesy_documents()
    if not archive:
        raise SearchFailed("Не удалось загрузить учебный архив. Повторите запрос.")

    if model_dir := os.getenv("LOCAL_AI_E5_DIR"):
        retrieve = SemanticIndex(archive, LocalE5(Path(model_dir))).search
    else:

        def retrieve(question):
            return search(question, archive)

    model = os.getenv("LOCAL_AI_OLLAMA_MODEL")
    generator = OllamaGenerator(model) if model else extractive_answer

    def answer(question: str) -> Answer:
        return answer_question(question, retrieve, generator, archive=archive)

    return answer


def create_app(
    build: Callable[[], Callable[[str], Answer]] = build_answerer,
) -> FastAPI:
    app = FastAPI(
        title="Local AI Workspace",
        description="Локальный поиск по учебному архиву с проверяемыми цитатами.",
    )
    get_answerer = lru_cache(maxsize=1)(build)

    @app.get("/health", summary="Проверка доступности API")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=Answer, summary="Вопрос по учебному архиву")
    def ask(payload: QuestionRequest) -> Answer:
        if not payload.question.strip():
            raise HTTPException(status_code=422, detail="Введите вопрос")
        try:
            return get_answerer()(payload.question)
        except (SearchFailed, OSError, ImportError, RuntimeError, ValueError) as error:
            raise HTTPException(
                status_code=503, detail="Не удалось выполнить поиск. Повторите запрос."
            ) from error

    return app


app = create_app()
