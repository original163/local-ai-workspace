# Local AI Workspace

[![CI](https://github.com/original163/local-ai-workspace/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/original163/local-ai-workspace/actions/workflows/ci.yml)

A local question-answering API for a small archive of survey records. Every confirmed answer is a verbatim citation with its filename and section number. If the archive cannot substantiate the requested fact, the API says so instead of borrowing a date from a nearby match.

## 30-second demo

![Two live local API requests: the answer for Южный cites section 4; the answer for Лесной says there is no confirmed deadline.](docs/assets/api-demo.gif)

| Question | API result |
| --- | --- |
| Какой плановый срок сдачи топографического плана объекта «Южный»? | `answered`: 25 December 2026 is the **planned** deadline, not proof of delivery. [Южный.txt · §4](examples/geodesy/documents/Южный.txt#L11-L12) |
| Какой плановый срок сдачи топографического плана объекта «Лесной»? | `no_answer`: the archive does not give a deadline for this site. No citation is returned. |

> Плановый срок сдачи топографического плана объекта «Южный» — 25 декабря 2026 года.

Both search methods rank the wrong site's deadline first for the second question. Separating retrieval from evidence verification prevents it from becoming an answer.

## Run locally

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/). The default mode is keyword retrieval plus extractive answers. It needs no model weights, API keys, or network after dependencies are installed.

```sh
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python -m uvicorn main:app --host 127.0.0.1
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or use:

```sh
curl -sS http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Какой плановый срок сдачи топографического плана объекта «Южный»?"}'
```

Replace «Южный» with «Лесной» to see the no-answer case. `GET /health` still returns `{"status":"ok"}`.

### Optional: semantic retrieval and a local LLM

1. Download the pinned ONNX weights and install the semantic extra as described in [Semantic search](docs/semantic-search.md). Set `LOCAL_AI_E5_DIR` to the directory containing `model.onnx` and `tokenizer.json`.
2. Run [Ollama](https://docs.ollama.com/) on `127.0.0.1:11434`, pull `qwen2.5:0.5b-instruct`, and set `LOCAL_AI_OLLAMA_MODEL=qwen2.5:0.5b-instruct`. Neither the API nor its tests download models automatically.
3. Restart the API. The model selects a citation from verified candidates. Its prose cannot replace the original quote. If the configured model is unavailable, the response is `search_only`, with verified excerpts but no answer.

In the [five-question comparison](examples/geodesy/questions.md), E5 moved the right source for the paraphrased question from rank 2 to rank 1. Top-1 went from 3/4 to 4/4 on the four answerable questions; both methods had 4/4 at top-3. This is a small fictional fixture, not a general benchmark.

## Scope and design

- This version loads eight sections from two fictional UTF-8 survey records. It answers supported questions about the performer, planned delivery date, or plan status. It does not claim general document QA or support arbitrary file uploads.
- The verifier checks the site, type of fact, requested date, and exact quotation. Conflicting or unsupported evidence is not promoted to an answer.
- The answer stage treats text from documents as data. The user-facing response contains only an eligible sentence from the source.
- [API contract](docs/answer-api.md) · [OpenSpec scenarios](openspec/changes/add-document-search/specs/document-search/spec.md) · [Technical design](openspec/changes/add-document-search/design.md)

![Local AI Workspace — survey map with a citation to section 4 of Южный.txt](docs/assets/cover.svg)
