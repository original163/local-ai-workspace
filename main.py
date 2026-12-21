from fastapi import FastAPI

app = FastAPI(title="Local AI Workspace")

# Задание 001. Добавь обработчик из specs/001-health.md.


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
