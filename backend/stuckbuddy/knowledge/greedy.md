---
id: greedy
title: Greedy choices and exchange arguments
tags: [greedy]
names: [greedy, exchange argument]
---
## Signals
You make a sequence of choices and want to maximize or minimize a total, and the constraints are too large for DP. Sorting the input by some key seems natural. Scheduling, picking intervals, assigning items to people.

## Core idea
Find a rule for the next choice that is always safe. Prove it with an exchange argument: take any optimal answer that differs from your choice, swap one element toward your choice, and show it does not get worse. Common rules: earliest deadline or end time first, largest or smallest first, best ratio first.

## Pitfalls
A greedy rule that works on the samples but has a counterexample. Before coding, try to break it with small cases, or brute force small inputs and compare. Ties in the sort key can matter.

## Sketch
Sort by the key your exchange argument justifies. Walk through the items, take an item if it keeps the state valid, and update the state.
