---
id: data-structures
title: Range query data structures
tags: [data structures]
names: [segment tree, fenwick tree, binary indexed tree, sparse table, ordered set, priority queue]
---
## Signals
Many interleaved updates and range queries (sum, min, max) with n and q around 2e5. "k-th smallest so far", "count elements less than x to the left".

## Core idea
A Fenwick tree gives prefix sums with point updates in O(log n). A segment tree handles any associative operation on ranges, and lazy propagation adds range updates. A sparse table answers static range min in O(1). Counting smaller elements to the left uses a Fenwick tree over compressed values while sweeping.

## Pitfalls
Forgetting coordinate compression when values are up to 1e9. Mixing 0-based and 1-based indices in a Fenwick tree. Lazy tags not pushed down before visiting children.

## Sketch
Compress values. Sweep the array; for each element query the structure for the needed count, then insert the element.
