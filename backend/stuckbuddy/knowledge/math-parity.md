---
id: math-parity
title: Math observations, parity and invariants
tags: [math, brute force]
names: [parity, invariant, pigeonhole]
---
## Signals
Operations are repeated many times and you ask whether a target state is reachable. Answers are a single yes/no or a formula. Constraints so large that simulation is impossible.

## Core idea
Look for an invariant: a quantity that the operation never changes, such as the parity of a sum, the total modulo k, or the gcd. If the invariant differs between start and target, the answer is no. Then check whether the invariant is the only obstacle. Pigeonhole arguments give existence results.

## Pitfalls
Guessing a formula from the samples without a proof. Missing a second invariant. Special cases such as n = 1 or all elements equal.

## Sketch
Simulate tiny inputs by brute force and tabulate answers. Find what stays constant under the operation. Express the answer in terms of that quantity.
