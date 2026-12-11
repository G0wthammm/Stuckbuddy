---
id: binary-search
title: Binary search on the answer
tags: [binary search]
names: [binary search, bisection, lower_bound, upper_bound, binary search on the answer]
---
## Signals
The question asks for the minimum or maximum value that satisfies a condition, such as "smallest time", "largest possible minimum" or "maximum k such that". If you can check "is the answer at most X?" quickly, but finding the answer directly is hard, think about monotonicity. Constraints like values up to 1e9 or 1e18 with n up to 2e5 are a strong hint.

## Core idea
Find a yes/no predicate check(x) that is monotonic: once it becomes true it stays true as x grows (or the reverse). Then search over x by halving the range. The total cost is log(range) times the cost of one check, so the check usually has to be O(n) or O(n log n).

## Pitfalls
Off-by-one errors in the loop bounds and an infinite loop when mid never moves. Overflow when computing mid or when the check multiplies large values. Forgetting to verify that the predicate really is monotonic. Choosing a high bound that is too small.

## Sketch
lo = smallest impossible or possible bound, hi = a bound that surely works. While the range has more than one candidate: mid = middle; if check(mid) keep the half containing the boundary. The boundary is the answer. Write check(x) as a separate greedy simulation.
