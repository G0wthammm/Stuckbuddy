---
id: strings
title: String techniques
tags: [strings, hashing]
names: [string hashing, kmp, prefix function, z-function, rolling hash]
---
## Signals
Finding a pattern in a text, counting distinct substrings, comparing substrings many times, periods and borders, palindromes.

## Core idea
Polynomial hashing compares any two substrings in O(1) after O(n) preprocessing. The prefix function or z-function finds all occurrences of a pattern in linear time and reveals periods. Many problems only need counting characters or comparing with the reversed string.

## Pitfalls
Hash collisions with a single small modulus; use two moduli or a 64-bit modulus. Quadratic substring creation in languages where slicing copies.

## Sketch
Precompute powers and prefix hashes. The hash of s[l..r] comes from two prefix hashes. Compare hashes instead of strings.
