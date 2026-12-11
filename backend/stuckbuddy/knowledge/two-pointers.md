---
id: two-pointers
title: Two pointers and sliding window
tags: [two pointers]
names: [two pointers, sliding window, two-pointer]
---
## Signals
You need the longest or shortest contiguous subarray or substring with a property, or the number of pairs with a sum constraint in a sorted array. Brute force over all pairs is O(n^2) and n is around 1e5 to 2e5. The property gets "more satisfied" or "less satisfied" as the window grows.

## Core idea
Keep a left and a right pointer. Move right forward to extend the window, and move left forward only while the window breaks the condition. Each pointer moves at most n times, so the total work is O(n). On sorted arrays, start the pointers at both ends and move the one that improves the sum toward the target.

## Pitfalls
The window property must be monotonic: shrinking a valid window must keep it valid (or the reverse). Negative numbers often break sum-based windows. Updating the answer at the wrong moment, before or after shrinking.

## Sketch
For right from 0 to n-1: add element right to the window state. While the window is invalid: remove element left and advance left. Update the answer with the current window.
