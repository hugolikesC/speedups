# Counting sample reads for two rolling averages

A replay tests every pair of trailing average widths at every endpoint with enough history. At tick t, each of the `initial + growth * t` probes supplies two readings. We count raw readings fetched when the outer average recomputes every inner average it needs.

Let the inner and outer widths be a + 1 and b + 1. Their combined lag is a + b. At each outer offset i, the inner window contains an arithmetic progression of reading counts.

An empty replay costs zero. Otherwise, for inner offset j and endpoint e, each visit splits n − 1 into six nonnegative parts

    i, b − i, j, a − j, e − a − b, n − 1 − e

Every split works, giving C(n + 4, 5) visits. Adding the second, fourth and fifth parts gives the sampled tick e − i − j. Symmetry gives mean tick (n − 1)/2 and mean readings per visit `2 * initial + (n - 1) * growth`. Missing data or reuse changes the count.
