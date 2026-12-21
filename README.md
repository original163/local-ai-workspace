![Local AI Workspace — survey map with a citation to section 4 of Южный.txt](docs/assets/cover.svg)

# Local AI Workspace

[![CI](https://github.com/original163/local-ai-workspace/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/original163/local-ai-workspace/actions/workflows/ci.yml)

Local AI Workspace is a document assistant designed to run locally. Each answer should include a **verbatim quote**, the **filename** and the **section number** so readers can verify the claim in the original document.

**Project status** · The FastAPI service exposes `GET /health`. Document ingestion, search and answer generation are specified but not yet implemented.

[Run locally](#run-locally) · [Search contract](openspec/changes/add-document-search/specs/document-search/spec.md) · [Test cases](examples/geodesy/questions.md) · [Technical documentation](#technical-documentation)

## Two sites, one deadline

Two fictional survey records mention dates, but only one gives a delivery deadline. The search contract requires the assistant to check both the site and the event before quoting a date.

| Question | Expected answer | Evidence |
| --- | --- | --- |
| When is the topographic plan for **Южный** due? | Planned for 25 December 2026. | [Южный.txt · §4](examples/geodesy/documents/Южный.txt#L11-L12) |
| When is the same plan due for **Лесной**? | The documents give no deadline for this site. | [Лесной.txt](examples/geodesy/documents/Лесной.txt) mentions fieldwork and a status update. |

> Плановый срок сдачи топографического плана объекта «Южный» — 25 декабря 2026 года.

The original wording matters. A planned date alone cannot establish that the work was delivered.

## Run locally

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13. Run from the repository root. The health check works without a model or a database.

```sh
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python -m uvicorn main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or run this in another terminal.

```sh
curl -i http://127.0.0.1:8000/health
```

Expect HTTP 200 and `{"status":"ok"}`. See the [API contract](specs/001-health.md) and [acceptance test](tests/test_health.py).

## How search will be evaluated

1. **Load** the [two survey records](examples/geodesy/documents/) as eight sections. Keep the [five reference questions and answers](examples/geodesy/questions.md) outside the index.
2. **Compare** keyword and semantic retrieval on the same sections. Record the rank of the correct section in the top three and measure latency.
3. **Check** that each quote supports the requested fact for the right site. Treat instructions embedded in the records as document text.
4. **Handle failures** separately. If generation fails, show retrieved passages with sources. If search fails, report the error so the user can retry.

## Technical documentation

- [Scope](openspec/changes/add-document-search/proposal.md) covers supported document types and the boundaries of the search API.
- [Design decisions](openspec/changes/add-document-search/design.md) explain how to preserve source references, rank passages and verify citations.
- [Implementation tasks](openspec/changes/add-document-search/tasks.md) track retrieval, answer generation and acceptance checks.

The specifications and sample records are in Russian. All sites, personnel and dates in the sample records are fictional.
