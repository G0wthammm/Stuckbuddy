---
id: games
title: Game theory
tags: [games]
names: [game theory, sprague-grundy, nim, winning position, losing position]
---
## Signals
Two players alternate moves, both play optimally, and you print who wins.

## Core idea
A position is losing if every move leads to a winning position, and winning if some move leads to a losing one. Compute this for small states by brute force and look for a pattern (often parity or a modulus). Sums of independent games use Grundy numbers, with xor deciding the winner.

## Pitfalls
Guessing the pattern from too few states. Forgetting that the player who cannot move loses (or wins, depending on the statement).

## Sketch
Brute force win/lose for small states with memoization. Print the table, find the pattern, then prove it.
