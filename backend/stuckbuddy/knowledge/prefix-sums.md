---
id: prefix-sums
title: Prefix sums and difference arrays
tags: [data structures, implementation]
names: [prefix sum, prefix sums, difference array, cumulative sum]
---
## Signals
Many queries ask for the sum, count or xor over a range. Many updates add a value to a whole range and you only need the final array. Subarray sum equal to k, or counting subarrays with a property based on sums.

## Core idea
Precompute p[i] = sum of the first i elements; then any range sum is p[r] - p[l-1] in O(1). For range additions, add at l and subtract at r+1, then take a prefix sum once at the end. Combining prefix sums with a hash map counts subarrays with a given sum.

## Pitfalls
Index shifts between 0-based and 1-based arrays. Overflow: sums of 2e5 values up to 1e9 need 64-bit integers. Forgetting the empty prefix p[0] = 0 when counting subarrays.

## Sketch
Build p with p[0] = 0 and p[i] = p[i-1] + a[i]. Answer each query from two prefix values. For counting, walk i and look up how many earlier prefixes equal p[i] - k.
