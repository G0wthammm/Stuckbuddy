# StuckBuddy

**A hint-only AI coach for Codeforces.** StuckBuddy reads your submission history, works out which topics you struggle with, and gives graded hints (nudge → approach → pseudocode) that are grounded in a technique knowledge base and checked by a guardrail, so they never hand you the full solution.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/G0wthammm/Stackbuddy)

![StuckBuddy dashboard](docs/dashboard.png)
<sub>Screenshot uses the bundled demo data.</sub>

## Why

Most "AI for coding practice" tools paste the answer, which kills the learning. Editorials have the same problem. StuckBuddy is built around three ideas:

1. **Hints come in levels.** You ask for one level at a time and try again in between.
2. **Hints are personal.** If your history shows you keep getting TLE on graph problems, the hint says so.
3. **The model is checked, not trusted.** Every hint passes a leak guardrail, and the whole pipeline is measured by an evaluation harness.

## Features

- **Weakness analysis.** Per-tag failure rate, wrong tries before AC, rating gap, and your most common failing verdict (WA / TLE / MLE / RE), with small samples shrunk toward a prior so one bad day doesn't define a topic.
- **Hybrid RAG.** BM25 + dense embeddings fused with Reciprocal Rank Fusion, then a reranker that uses the problem's tags and the section each hint level needs.
- **3-level hint ladder** with problem tags hidden until level 2 (tags are spoilers).
- **"You've solved something similar".** Links to solved problems that share the technique.
- **Leak guardrail.** A rule-based classifier for code, step-by-step pseudocode and early technique names. On a violation, the model is retried with feedback, and a deterministic cleanup runs as a last resort.
- **Spaced repetition (SM-2)** on weak topics, with practice problems picked slightly above your level.
- **Pluggable LLM.** Offline templates (no key), Claude, OpenAI, or a free local model through Ollama.
- **Evaluation harness** for retrieval, guardrail and end-to-end hint quality.

## How it works

```mermaid
flowchart LR
    CF[Codeforces API] -->|rate-limited + cached| C[Client]
    C --> A[Weakness analysis]
    A --> R[Recommender + SM-2]
    KB[(Technique notes<br/>19 notes x 4 sections)] --> H[Hybrid retriever<br/>BM25 + dense + RRF + rerank]
    A --> P[Prompt builder]
    H --> P
    P --> L[LLM]
    L --> G{Guardrail}
    G -->|pass| U[Hint]
    G -->|fail| L
    G -->|fail twice| X[Deterministic cleanup] --> U
```

| Step | File | What happens |
|---|---|---|
| Fetch | `backend/stuckbuddy/codeforces.py` | Calls `user.info`, `user.status`, `user.rating`, `problemset.problems`, at most one request every 2 s, with a disk cache. |
| Analyse | `analysis.py` | Groups submissions into attempts and scores each tag: `0.5 * fail rate + 0.3 * struggle + 0.2 * rating gap`. |
| Retrieve | `retrieval/hybrid.py` | Section-level chunks from `knowledge/*.md`. BM25 and dense rankings are fused with RRF (k = 60), then boosted by tag overlap and hint level. |
| Generate | `hints.py`, `llm.py` | Level-specific rules, retrieved notes as the only knowledge, the student's weakness and similar solved problems. |
| Check | `guardrail.py` | Level 1: no technique names, no code. Level 2: no code, no step-by-step pseudocode. Level 3: no real code. Length limits at every level. |
| Schedule | `scheduler.py`, `recommender.py` | SM-2 per topic; candidates in `[target - 100, target + 200]`, preferring focused, popular problems. |

## Evaluation

Run it with `python -m eval.run_eval` from `backend/`. It writes `eval/results.md`. Current results (LSA embeddings, offline provider):

**Retrieval** over 36 hand-written problems with known techniques:

| Query | Retriever | Reranker | Hit@1 | Recall@3 | MRR |
|---|---|---|---|---|---|
| name + statement | BM25 | off | 58.3% | 72.2% | 0.696 |
| name + statement | dense | off | 58.3% | 83.3% | 0.731 |
| name + statement | hybrid | off | 61.1% | 75.0% | 0.723 |
| + tags | BM25 | on | 91.7% | 100% | 0.958 |
| + tags | dense | on | **97.2%** | 100% | **0.986** |
| + tags | hybrid | on | 91.7% | 100% | 0.958 |

What this shows:
- Tags are the strongest signal, and the tag-aware reranker adds 5 to 14 points of Hit@1 on top of them.
- With text only, hybrid has the best Hit@1 and dense has the best Recall@3, but every retriever stays near 60% Hit@1. That is the clearest place to improve (see Roadmap).
- On this small set, dense + rerank edges out hybrid by two cases. Pick the mode with `STUCKBUDDY_RETRIEVAL`.

**Guardrail** on 30 labelled hints (15 leaky, 15 safe): precision 100%, recall 100%. The labelled set is small and was written alongside the rules, so treat this as a regression test rather than a real-world accuracy number. Adding real model outputs to `eval/guardrail_cases.jsonl` is the next step.

**End-to-end** (36 problems x 3 levels): 19.4% of level-1 first drafts broke the rules. After retry and cleanup, 0% did. 88.9% of level-2 hints were grounded in the correct technique. Re-run with `STUCKBUDDY_LLM=anthropic` or `openai` to measure a real model.

## Quick start

Requirements: Python 3.10+ and Node 18+.

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
STUCKBUDDY_OFFLINE=1 uvicorn stuckbuddy.api:app --reload   # demo data; drop OFFLINE for your real handle

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev        # http://localhost:5173
```

On Windows PowerShell, set variables with `$env:STUCKBUDDY_OFFLINE="1"` before the `uvicorn` command.

Tests and evaluation:

```bash
cd backend
pytest                       # 39 tests, no network needed
python -m eval.run_eval      # retrieval + guardrail + end-to-end report
```

## Deployment

The repo deploys as one Docker service: the image builds the React dashboard and FastAPI serves it next to the API.

**Render (free):** click the **Deploy to Render** button above, sign in with GitHub, and confirm. Render reads `render.yaml`, builds the `Dockerfile`, and gives you a URL like `https://stuckbuddy.onrender.com`. Leave the API key fields empty to use offline hints, or set `STUCKBUDDY_LLM=anthropic` plus a key for real model hints.

Things to know about the free tier:
- The service sleeps after about 15 minutes without traffic, so the first visit afterwards takes 30–60 seconds.
- The disk is temporary: hint history and the review schedule reset when the service restarts. Add a Render disk or a hosted database to keep them.

**Anywhere else with Docker:**

```bash
docker build -t stuckbuddy .
docker run -p 8000:8000 stuckbuddy    # http://localhost:8000
```

On a deployed instance, the handle `demo` always loads the sample profile, so visitors without a Codeforces account can try it. Change it with `STUCKBUDDY_DEMO_HANDLE`.

### Configuration

Copy `backend/.env.example` and export the values you need.

| Variable | Default | Options |
|---|---|---|
| `STUCKBUDDY_OFFLINE` | `0` | `1` serves bundled demo data for any handle |
| `STUCKBUDDY_LLM` | `offline` | `offline`, `anthropic`, `openai` |
| `STUCKBUDDY_MODEL` | provider default | any model name |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` | | your key |
| `OPENAI_BASE_URL` | OpenAI | `http://localhost:11434/v1` for Ollama (free, local) |
| `STUCKBUDDY_EMBEDDER` | `lsa` | `st` for sentence-transformers (`pip install sentence-transformers`) |
| `STUCKBUDDY_RETRIEVAL` | `hybrid` | `hybrid`, `dense`, `bm25` |
| `STUCKBUDDY_DEMO_HANDLE` | `demo` | handle that always gets the sample data |
| `STUCKBUDDY_STATIC_DIR` | empty | folder of the built dashboard to serve at `/` (set in the Docker image) |

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/profile/{handle}` | Rating, rating history, solved and stuck counts |
| GET | `/api/weaknesses/{handle}` | Per-tag stats, insights, stuck problems |
| POST | `/api/hint` | `{problem_key, level, handle?, statement?, tried?}` → hint, sources, guardrail report |
| GET | `/api/practice/{handle}` | Next problems and the review schedule |
| POST | `/api/practice/{handle}/review` | `{tag, outcome}` updates the SM-2 schedule |
| GET | `/api/hints/{handle}` | Hint history |

Interactive docs are at `http://localhost:8000/docs` while the backend runs.

## Project structure

```
backend/
  stuckbuddy/
    codeforces.py      API client: rate limit, cache, offline fixtures
    analysis.py        weakness scoring
    corpus.py          note parsing and section chunking
    knowledge/         19 technique notes (the RAG corpus)
    retrieval/         BM25, dense (LSA / sentence-transformers), hybrid + RRF + rerank
    llm.py             offline / Anthropic / OpenAI-compatible providers
    hints.py           prompt building, retry loop
    guardrail.py       leak classifier and cleanup
    scheduler.py       SM-2 spaced repetition
    recommender.py     next-problem selection
    store.py           SQLite: hint log, review schedule
    api.py             FastAPI routes
  eval/                retrieval and guardrail datasets, run_eval.py
  tests/               pytest suite
  scripts/make_fixtures.py   generates the synthetic demo data
frontend/              React + Vite dashboard (Recharts)
```

## Notes

- **Demo data is synthetic.** `scripts/make_fixtures.py` generates problems and a demo user in the exact shape of the Codeforces API. Live mode uses the real API.
- **No scraping.** Codeforces' API has no statements or editorials, so the knowledge base is a set of original technique notes. You can paste a statement into the hint panel to improve retrieval.

## Roadmap

- [ ] Neural embeddings and a cross-encoder reranker; re-run the eval to measure the gain on statement-only queries
- [ ] Add real LLM outputs to the guardrail dataset, and try an LLM-as-judge leak check
- [ ] Browser extension that adds the hint ladder to Codeforces problem pages
- [ ] Track rating change against hint usage over time

## License

MIT
