---
id: sorting
title: Sorting to reveal structure
tags: [sortings]
names: [custom comparator]
---
## Signals
The order of the input does not matter for the answer, only the multiset does. You need pairs that are close in value, or the k-th smallest element. A condition compares elements, such as "a[i] <= a[j]".

## Core idea
Sorting turns many questions about "any pair" into questions about neighbours or prefixes. After sorting, the best partner for an element is often adjacent, and conditions become monotonic, which enables two pointers or binary search.

## Pitfalls
Losing original indices when the output needs them; sort pairs of (value, index). Comparators that are not strict weak orderings. Sorting inside a loop and making the solution O(n^2 log n).

## Sketch
Attach original indices if needed, sort by the key, then scan once, comparing each element with its neighbour or with a running best.
