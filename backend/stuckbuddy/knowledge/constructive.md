---
id: constructive
title: Constructive algorithms
tags: [constructive algorithms]
names: [constructive]
---
## Signals
"Output any array or permutation that satisfies ...", "print -1 if impossible". Several valid answers are accepted.

## Core idea
Solve tiny cases by hand (n = 1, 2, 3, 4) and look for a pattern you can extend. Decide first when it is impossible, often because of parity or a counting bound. Then build a simple, regular answer: alternate, reverse, put the largest first, pair elements up.

## Pitfalls
Missing the impossible cases. A pattern that works for even n but not odd n. Not writing a checker for your own output.

## Sketch
Write a brute force for small n that prints all valid answers. Look at them for a structure. Prove the impossibility condition, then generate the pattern in O(n).
