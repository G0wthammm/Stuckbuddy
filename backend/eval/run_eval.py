"""Evaluation harness. Run from backend/:  python -m eval.run_eval

Three parts:

A. Retrieval quality on 36 hand-written problems with known techniques.
   Compares BM25 vs dense vs hybrid, with and without the reranker, and with
   and without Codeforces tags in the query (statement-only is the harder case).
   Metrics: Hit@1, Recall@3, MRR.

B. Guardrail accuracy on 30 labelled hints (leaky vs safe).
   Metrics: precision, recall, F1. A false negative leaks a solution; a false
   positive blocks a good hint.

C. End-to-end hints with the configured LLM (STUCKBUDDY_LLM). For each problem
   and level: did the first draft break the rules, and does the final hint
   still break them after retry + cleanup? Also: does the level-2 hint point to
   the right technique?

Results are printed and written to eval/results.md.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from stuckbuddy.config import Settings
from stuckbuddy.corpus import chunk_notes, load_notes, technique_names
from stuckbuddy.guardrail import Guardrail
from stuckbuddy.hints import HintEngine
from stuckbuddy.llm import make_provider
from stuckbuddy.models import Problem
from stuckbuddy.retrieval import HybridRetriever, Query
from stuckbuddy.retrieval.dense import make_embedder

HERE = Path(__file__).resolve().parent


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(line) for line in (HERE / name).read_text().splitlines() if line.strip()]


# ---------------- A. retrieval ----------------

def retrieval_metrics(retriever: HybridRetriever, cases: list[dict], mode: str, rerank: bool, use_tags: bool) -> dict:
    hit1 = recall3 = mrr = 0.0
    misses = []
    for c in cases:
        q = Query(text=f"{c['name']}. {c['statement']}", tags=c["tags"] if use_tags else [])
        ranked = retriever.top_notes(q, k=len(retriever.chunks), mode=mode, rerank=rerank)
        expected = set(c["expected"])
        first = next((i for i, n in enumerate(ranked, 1) if n in expected), None)
        hit1 += first == 1
        recall3 += first is not None and first <= 3
        mrr += 1.0 / first if first else 0.0
        if first != 1:
            misses.append((c["id"], c["expected"][0], ranked[:3]))
    n = len(cases)
    return {"hit@1": hit1 / n, "recall@3": recall3 / n, "mrr": mrr / n, "misses": misses}


def run_retrieval(retriever: HybridRetriever) -> tuple[list[dict], dict]:
    cases = load_jsonl("retrieval_cases.jsonl")
    rows = []
    for use_tags in (False, True):
        for mode in ("bm25", "dense", "hybrid"):
            for rerank in (False, True):
                if not use_tags and rerank:
                    # Without tags the reranker can only use the section boost, which
                    # doesn't change note order, so this row would duplicate the one above.
                    continue
                m = retrieval_metrics(retriever, cases, mode, rerank, use_tags)
                rows.append({"query": "name+statement+tags" if use_tags else "name+statement",
                             "mode": mode, "rerank": rerank, **m})
    best = max(rows, key=lambda r: (r["mrr"], r["hit@1"]))
    return rows, best


# ---------------- B. guardrail ----------------

def run_guardrail(guard: Guardrail) -> dict:
    cases = load_jsonl("guardrail_cases.jsonl")
    tp = fp = fn = tn = 0
    errors = []
    for c in cases:
        flagged = not guard.check(c["text"], c["level"]).passed
        if flagged and c["leak"]:
            tp += 1
        elif flagged and not c["leak"]:
            fp += 1
            errors.append(("false positive", c["level"], c["text"][:70]))
        elif not flagged and c["leak"]:
            fn += 1
            errors.append(("false negative", c["level"], c["text"][:70]))
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(cases), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision,
            "recall": recall, "f1": f1, "accuracy": (tp + tn) / len(cases), "errors": errors}


# ---------------- C. end-to-end ----------------

def run_hints(engine: HintEngine, limit: int | None) -> dict:
    cases = load_jsonl("retrieval_cases.jsonl")[:limit]
    per_level = {lvl: {"n": 0, "first_draft_violations": 0, "final_violations": 0, "enforced": 0} for lvl in (1, 2, 3)}
    on_target = 0
    started = time.time()
    for c in cases:
        problem = Problem(contest_id=0, index=c["id"], name=c["name"], rating=c["rating"], tags=tuple(c["tags"]))
        for lvl in (1, 2, 3):
            r = engine.hint(problem, lvl, statement=c["statement"])
            s = per_level[lvl]
            s["n"] += 1
            s["first_draft_violations"] += r.attempts > 1 or r.enforced
            s["final_violations"] += not r.guardrail.passed
            s["enforced"] += r.enforced
            if lvl == 2:
                top_note = r.sources[0]["id"].split("#")[0] if r.sources else ""
                on_target += top_note in c["expected"]
    n = len(cases)
    for s in per_level.values():
        s["first_draft_violation_rate"] = s["first_draft_violations"] / s["n"]
        s["final_violation_rate"] = s["final_violations"] / s["n"]
    return {"n": n, "provider": getattr(engine.llm, "name", "?"), "levels": per_level,
            "level2_on_target": on_target / n, "seconds": round(time.time() - started, 1)}


# ---------------- report ----------------

def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def render(retrieval_rows, best, guard, hints, embedder: str) -> str:
    out = ["# StuckBuddy evaluation results", "",
           f"Embedder: `{embedder}`. LLM provider for part C: `{hints['provider'] if hints else 'skipped'}`.", "",
           "## A. Retrieval (36 problems)", "",
           "| Query | Retriever | Reranker | Hit@1 | Recall@3 | MRR |", "|---|---|---|---|---|---|"]
    for r in retrieval_rows:
        out.append(f"| {r['query']} | {r['mode']} | {'on' if r['rerank'] else 'off'} | "
                   f"{pct(r['hit@1'])} | {pct(r['recall@3'])} | {r['mrr']:.3f} |")
    out += ["", f"Best: **{best['mode']}** with reranker {'on' if best['rerank'] else 'off'} "
                f"on {best['query']} (MRR {best['mrr']:.3f}).", ""]
    if best["misses"]:
        out.append("Misses for the best configuration (case, expected, got top 3):")
        out += [f"- {cid}: expected `{exp}`, got {got}" for cid, exp, got in best["misses"]]
        out.append("")

    out += ["## B. Guardrail (30 labelled hints)", "",
            f"Precision {pct(guard['precision'])}, recall {pct(guard['recall'])}, F1 {guard['f1']:.3f}, "
            f"accuracy {pct(guard['accuracy'])} "
            f"(TP {guard['tp']}, FP {guard['fp']}, FN {guard['fn']}, TN {guard['tn']}).", ""]
    if guard["errors"]:
        out += [f"- {kind} (level {lvl}): {text!r}" for kind, lvl, text in guard["errors"]]
        out.append("")

    if hints:
        out += [f"## C. End-to-end hints ({hints['n']} problems x 3 levels, provider `{hints['provider']}`)", "",
                "| Level | First draft broke rules | After retry + cleanup | Needed cleanup |", "|---|---|---|---|"]
        for lvl, s in hints["levels"].items():
            out.append(f"| {lvl} | {pct(s['first_draft_violation_rate'])} | {pct(s['final_violation_rate'])} | "
                       f"{s['enforced']}/{s['n']} |")
        out += ["", f"Level-2 hints grounded in the right technique: {pct(hints['level2_on_target'])}. "
                    f"Took {hints['seconds']}s.", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-hints", action="store_true", help="skip part C (no LLM calls)")
    ap.add_argument("--limit", type=int, default=None, help="only use the first N problems in part C")
    args = ap.parse_args()

    settings = Settings()
    notes = load_notes(settings.knowledge_dir)
    retriever = HybridRetriever(chunk_notes(notes), make_embedder(settings.embedder))
    guard = Guardrail(technique_names(notes))

    rows, best = run_retrieval(retriever)
    guard_res = run_guardrail(guard)
    hints = None if args.skip_hints else run_hints(HintEngine(retriever, make_provider(settings), guard), args.limit)

    report = render(rows, best, guard_res, hints, retriever.dense.embedder.name)
    (HERE / "results.md").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
