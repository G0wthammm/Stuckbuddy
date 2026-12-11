# StuckBuddy evaluation results

Embedder: `lsa`. LLM provider for part C: `offline`.

## A. Retrieval (36 problems)

| Query | Retriever | Reranker | Hit@1 | Recall@3 | MRR |
|---|---|---|---|---|---|
| name+statement | bm25 | off | 58.3% | 72.2% | 0.696 |
| name+statement | dense | off | 58.3% | 83.3% | 0.731 |
| name+statement | hybrid | off | 61.1% | 75.0% | 0.723 |
| name+statement+tags | bm25 | off | 83.3% | 100.0% | 0.907 |
| name+statement+tags | bm25 | on | 91.7% | 100.0% | 0.958 |
| name+statement+tags | dense | off | 83.3% | 100.0% | 0.912 |
| name+statement+tags | dense | on | 97.2% | 100.0% | 0.986 |
| name+statement+tags | hybrid | off | 86.1% | 100.0% | 0.931 |
| name+statement+tags | hybrid | on | 91.7% | 100.0% | 0.958 |

Best: **dense** with reranker on on name+statement+tags (MRR 0.986).

Misses for the best configuration (case, expected, got top 3):
- r13: expected `dp-basics`, got ['strings', 'dp-basics', 'bfs-dfs']

## B. Guardrail (30 labelled hints)

Precision 100.0%, recall 100.0%, F1 1.000, accuracy 100.0% (TP 15, FP 0, FN 0, TN 15).

## C. End-to-end hints (36 problems x 3 levels, provider `offline`)

| Level | First draft broke rules | After retry + cleanup | Needed cleanup |
|---|---|---|---|
| 1 | 19.4% | 0.0% | 7/36 |
| 2 | 0.0% | 0.0% | 0/36 |
| 3 | 0.0% | 0.0% | 0/36 |

Level-2 hints grounded in the right technique: 88.9%. Took 0.1s.

