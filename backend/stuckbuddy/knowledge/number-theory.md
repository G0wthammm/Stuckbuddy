---
id: number-theory
title: Number theory toolkit
tags: [number theory, math]
names: [gcd, lcm, sieve, modular inverse, prime factorization, euclid, fermat]
---
## Signals
Divisibility, gcd or lcm, primes, "modulo 1e9+7", counting divisors, values up to 1e7 for sieves or up to 1e12 for trial division up to the square root.

## Core idea
gcd with Euclid's algorithm is O(log). Factorize by trial division up to sqrt(n), or precompute the smallest prime factor with a sieve for many queries. Division under a prime modulus uses the modular inverse via fast exponentiation. Many problems reduce to "the gcd of all elements" or "the multiset of prime exponents".

## Pitfalls
Overflow in a*b before taking the modulus. Forgetting the leftover prime factor larger than sqrt(n) after trial division. Negative numbers with the modulo operator.

## Sketch
Precompute the smallest prime factor up to the max value. For each number, repeatedly divide by its smallest prime factor to get the factorization. Combine the counts as the problem asks.
