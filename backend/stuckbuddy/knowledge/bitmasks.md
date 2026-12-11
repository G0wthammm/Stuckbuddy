---
id: bitmasks
title: Bitmasks and bitwise reasoning
tags: [bitmasks]
names: [bitmask, bitmasks, bitmask dp, xor trick, subset enumeration]
---
## Signals
n is tiny (up to 20) and you need to consider subsets. The problem mentions xor, and, or. Values up to 2^30 and the answer depends on each bit separately.

## Core idea
Treat each bit independently: often the answer for one bit does not affect the others, so you count or decide bit by bit from the highest. For small n, a mask from 0 to 2^n - 1 represents a subset, and DP over masks handles "visited set" states. xor has useful identities: a xor a = 0, and prefix xors give range xors.

## Pitfalls
Operator precedence: write parentheses around bit operations. Shifting a 32-bit int by 31 or more. 2^n * n states only fit when n is about 20.

## Sketch
For bit from high to low: decide whether this bit can be set in the answer given the bits already fixed. Or: dp[mask] over all masks, extending each mask by one unused element.
