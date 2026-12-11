---
id: implementation
title: Implementation and careful simulation
tags: [implementation, brute force]
names: []
---
## Signals
The statement tells you exactly what to do, the constraints are small enough to simulate, and the difficulty is getting every detail right.

## Core idea
Check whether straightforward simulation fits the time limit: count the operations. Write the solution in small steps with clear variable names. Brute force over all options when the search space is small (for example 2^15 or 10^6 cases).

## Pitfalls
Misreading the statement. Edge cases: n = 1, all equal, maximum values. Output format. Multiple test cases: reset all global state between tests.

## Sketch
Restate the rules in your own words, list edge cases, simulate exactly, and test on the samples and on your own edge cases.
