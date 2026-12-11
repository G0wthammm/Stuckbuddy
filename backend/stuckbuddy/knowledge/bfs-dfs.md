---
id: bfs-dfs
title: Graph traversal with BFS and DFS
tags: [graphs, dfs and similar, shortest paths]
names: [bfs, dfs, breadth-first search, depth-first search, flood fill, connected components]
---
## Signals
Grid of cells with walls, "minimum number of moves", connected regions, reachability. Unweighted edges, or the state is a position plus a small amount of extra information.

## Core idea
BFS explores in order of distance, so in an unweighted graph the first time you reach a node is its shortest distance. DFS explores as deep as possible and is natural for components, cycle detection and tree properties. Model the problem as a graph first: decide what a node is and what an edge is.

## Pitfalls
Marking nodes visited when popped instead of when pushed, which causes duplicates and TLE. Recursion depth with DFS on 2e5 nodes. Grid bounds checks. Forgetting that the graph may be disconnected.

## Sketch
Push the start with distance 0. While the queue is not empty: pop a node, and for each neighbour not yet visited set its distance and push it. For components, start a traversal from every unvisited node.
