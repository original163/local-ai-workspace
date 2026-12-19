![Local AI Workspace — survey map with a citation to section 4 of Южный.txt](docs/assets/cover.svg)

# Local AI Workspace

A local document assistant designed to answer questions with **verbatim quotes** and **traceable sources**. The first test case is a pair of fictional land surveys. Both mention dates. Only one gives a delivery deadline.

**Working today** · FastAPI health endpoint and its acceptance test<br>
**Specified** · Document search, citations and fallback behavior<br>
**Next** · Load the two UTF-8 files and preserve each section’s original text, filename and number.

[Run locally](#run-locally) · [Search contract](openspec/changes/add-document-search/specs/document-search/spec.md) · [Test cases](examples/geodesy/questions.md) · [План на русском](docs/learning-plan.md)

## Two sites, one deadline

What happens when the best keyword match belongs to the wrong site? The table shows the expected behavior from the specification. Search results have yet to be measured.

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

Expect HTTP 200 and `{"status":"ok"}`. See the [API contract](specs/001-health.md), [acceptance test](tests/test_health.py) and [first exercise](docs/first-exercise.md).

## How search will be evaluated

1. **Load** the [two survey records](examples/geodesy/documents/) as eight sections. Keep the [five reference questions and answers](examples/geodesy/questions.md) outside the index.
2. **Compare** keyword and semantic retrieval on the same sections. Record the rank of the correct section in the top three and measure latency.
3. **Check** that each quote supports the requested fact for the right site. Treat instructions embedded in the records as document text.
4. **Handle failures** separately. If generation fails, show retrieved passages with sources. If search fails, report the error so the user can retry.

## Engineering notes

| Milestone | What to review |
| --- | --- |
| Day 1 · Service health | [Failing test and scaffold](https://github.com/original163/local-ai-workspace/commit/5e7c05a13f133de15644b9095f27947494e88acb) → [working endpoint](main.py) |
| Day 2 · Search contract | [Scope](openspec/changes/add-document-search/proposal.md) · [Design decisions](openspec/changes/add-document-search/design.md) · [Implementation tasks](openspec/changes/add-document-search/tasks.md) |

The [development workflow](docs/sdd-workflow.md), requirements and sample records are in Russian. All sites, personnel and dates in the sample records are fictional.
