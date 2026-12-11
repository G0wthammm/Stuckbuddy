---
id: combinatorics
title: Combinatorics and counting
tags: [combinatorics, math]
names: [combinatorics, binomial, ncr, inclusion-exclusion, stars and bars]
---
## Signals
"Count the number of arrays or ways", answer modulo a prime, n up to 2e5. Choosing positions, arranging items with repetition.

## Core idea
Count by choosing a structure: fix something (the position of the maximum, the first element) and multiply independent choices. Use binomial coefficients with precomputed factorials and inverse factorials. Inclusion-exclusion handles "at least one" conditions. Contribution technique: count how many times each element contributes to the total instead of enumerating objects.

## Pitfalls
Double counting when the same object can be built in two ways. Forgetting inverse factorials. Off-by-one in stars and bars.

## Sketch
Precompute factorials and inverses up to n. Express the count as a sum over a fixed parameter of products of binomials.
