---
id: dijkstra
title: Shortest paths with weights
tags: [shortest paths, graphs]
names: [dijkstra, bellman-ford, floyd-warshall, 0-1 bfs, shortest path]
---
## Signals
Edges have different non-negative costs and you need the cheapest path. A state graph where moves cost different amounts. n and m around 2e5.

## Core idea
Dijkstra repeatedly takes the unsettled node with the smallest tentative distance from a priority queue and relaxes its edges. With non-negative weights, that distance is final. Edge weights of only 0 and 1 allow a deque instead of a heap. Negative weights need Bellman-Ford; all pairs on small n needs Floyd-Warshall.

## Pitfalls
Processing stale heap entries: skip an entry if its distance is larger than the stored one. Using int when distances reach 1e14. Using Dijkstra with negative edges.

## Sketch
dist[start] = 0, push (0, start). Pop the smallest; skip if stale; for each edge, if dist[u] + w improves dist[v], update and push.
