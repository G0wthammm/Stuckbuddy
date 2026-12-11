---
id: dp-basics
title: Dynamic programming on prefixes
tags: [dp]
names: [dynamic programming, dp, memoization, knapsack, tabulation]
---
## Signals
Greedy choices fail on small counterexamples, and the problem has overlapping choices: "number of ways", "minimum cost to reach", "maximum value using the first i items". n is around 5000 for O(n^2) or 1e5 for O(n) states. Counting modulo 1e9+7 is a strong hint.

## Core idea
Define a state that captures everything the future needs to know, such as dp[i] = best answer for the first i elements, often with one extra dimension (last choice, remaining capacity). Write the transition from smaller states, set the base cases, and decide the order of computation. Complexity is the number of states times the cost per transition.

## Pitfalls
A state that forgets information the transition needs. Wrong iteration order in 0/1 knapsack, which reuses an item twice. Forgetting the modulo on every addition. Memory blow-up: keep only the previous row when possible.

## Sketch
State: what does dp[i][j] mean in one sentence? Base: dp at the start. Transition: for each state, try each choice and update from the previous states. Answer: which state holds the final result?
