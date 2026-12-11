---
id: trees
title: Tree techniques
tags: [trees, dfs and similar]
names: [tree dp, lca, euler tour, rerooting, tree diameter]
---
## Signals
The input is n nodes and n-1 edges. Questions about subtrees, paths between nodes, distances, or choosing nodes with constraints on neighbours.

## Core idea
Root the tree and compute values bottom-up from children (tree DP), such as subtree sizes or best answers in a subtree. Path questions use depth and the lowest common ancestor. The diameter is found with two traversals. Rerooting moves the root across an edge to get answers for every root in O(n).

## Pitfalls
Recursion depth on a path-shaped tree; use an iterative order. Treating the parent as a child. Double counting when combining children.

## Sketch
Pick a root, compute a parent array and a processing order. Process nodes in reverse order to combine children's values into the parent.
