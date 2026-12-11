---
id: dsu
title: Disjoint set union
tags: [dsu, graphs]
names: [dsu, union-find, union find, disjoint set]
---
## Signals
Elements are merged into groups over time and you need to know whether two are in the same group, or the size of a group. Adding edges one by one and tracking components. Kruskal-style "connect cheapest first".

## Core idea
Each group is a tree with a representative root. find walks to the root with path compression; union attaches the smaller tree under the larger. Both are almost O(1). Process operations offline in a clever order, such as sorting edges by weight or reversing deletions into additions.

## Pitfalls
Forgetting path compression and getting TLE on long chains. Updating size on the wrong root. DSU cannot split groups; deletions need a reversed order.

## Sketch
parent[i] = i, size[i] = 1. find follows parents to the root and compresses. union finds both roots, and if different attaches the smaller one and adds sizes.
