# Equal peak capacity can give different call counts

**The built-in LRU with P permanent entries can make fewer evaluator calls than chain. It can never make more.** Both start cold. Each string ID has one stable, reusable answer. Chain keeps all answers available through a list and trims to the K most recently used distinct IDs at its end.

| Lists in order | K | P | Chain calls | LRU calls |
|---|---:|---:|---:|---:|
| `[a] [b] [a]` | 1 | 2 | 3 | 2 |
| `[a b c d] [a e c d]` | 2 | 4 | 6 | 5 |
| `[a b c d] [e a c d]` | 2 | 4 | 6 | 6 |

In the first example, chain drops a after serving b. Three requests are minimal. With two requests, either both IDs are new or both caches hit on the repeat.

In the second example, chain retains only c and d after the first list. The larger cache still has a and reuses it before admitting e. Swapping e and a in the third example makes e evict a just before reuse. Both orderings end with the same two most recent IDs.

## Why the inequality holds

Let C be chain's incoming IDs and D the current list's distinct IDs. P is the largest size of their union over the stream. A hit in chain comes from C or from an earlier request in this list. In either case every distinct ID touched since that ID's previous use belongs to C or D. For an incoming hit this follows because C contains the most recent distinct IDs at entry.

At most P−1 other IDs have intervened. An LRU with P entries therefore hits at this same position. Its miss positions form a subset of chain's.

## A tight gap

For B nonempty lists, with B at least one, the first list has identical counts. While C has fewer than K IDs it still contains every previously seen ID. Once C has K IDs, chain makes at most P−K calls per list because it evaluates each member of D outside C once. Thus the extra calls are at most **(B−1) × max(P−K, 0)**. The counts always agree when P is at most K.

For P greater than K, repeat one list of P distinct IDs B times. LRU makes P calls. Chain makes P + (B−1)(P−K), attaining the bound. This also maximizes the ratio for these B, K and P since LRU must evaluate at least P distinct IDs. Both the difference and the ratio grow without limit even with K and P fixed. An empty stream costs zero calls for both.

The larger LRU receives the peak size in advance and can retain P answers across lists. Chain retains at most K there. Equal peak entry counts say little about byte usage, answer lifetimes or elapsed time.

## Reproduce

Run in this directory with Python 3.10 or later.

```sh
python3 -B examples.py
python3 -B check.py
```

The examples model chain's eviction policy with an ordered dictionary and use the actual `functools.lru_cache` for LRU. The check independently recovers incoming IDs and reuse distances from request history. It covers every nonempty word up to length five on three symbols, every partition into nonempty lists and K from one to four, plus empty lists and larger examples. All data are synthetic.
