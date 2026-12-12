# Offline catalogue operations with shifting demand

`cases(seed)` yields three batches as `(name, fn, make_items, key)`. Each factory starts a local generator from the same integer seed and creates a fresh list. The direct answer is `[fn(item) for item in make_items()]`. A dictionary can reuse answers within one batch under `key(item)`, or under the whole item when `key` is `None`.

| Batch | Operation | What changes |
|---|---|---|
| `n-pick-zones` | Read the zone letter from 4,096 warehouse locations. | Each zone has a popular forward bin. The chance of picking from a new reserve bin rises throughout the wave. Hashing a fresh string can cost more than reading its first letter. |
| `n-casepacks` | Quote 640 replenishment orders using any number of packs at the listed prices. | Special requests give way to recurring branch orders. Rows contain mutable lists. The projection keeps the requested quantity and the ordered size and price pairs. Product and branch labels do not affect the quote. |
| `n-kit-counts` | Group picked parts by stock number for 1,536 packing jobs. | Four waves alternate between recurring single parts and recurring furniture kits. The same number of cache hits can save very different amounts of work. |

A quote contains the minimum price in cents and sorted pack counts. Equal prices favor the smallest feasible next pack. An impossible exact fill returns `None`, a valid reusable answer.

Each kit wave has 192 distinct one-off jobs and 12 jobs repeated 16 times each. This gives 204 distinct keys and 180 repeat positions in 384 rows. Every wave contains equally many single parts and kits. Only the assignment of frequent jobs to those two categories changes.

## Check

Run with Python 3.10 or newer and the standard library.

```sh
python3 -B check.py
```

The check compares fresh direct and dictionary results, verifies wave frequencies, counts parts independently and enumerates pack combinations to check prices and ties. It also checks that repeated factory calls preserve values and create distinct rows.
