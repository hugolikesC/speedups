# How large must an ordinary LRU be?

Start both caches empty on a fixed finite stream of lists. IDs are plain
strings with stable, reusable answers. Every miss admits its answer. Delayed
eviction keeps all incoming and new answers through each list, then retains
the `K ≥ 1` most recently used distinct IDs. Ordinary LRU has one permanent
capacity and evicts immediately.

## Exact minimum

Flatten the stream for numbering requests only. At a repeated request `i`,
its **stack distance** `d(i)` counts distinct IDs strictly between the
previous occurrence of that ID and `i`. Let `H` be the positions where
delayed eviction hits. The least ordinary capacity preserving every such hit is

```text
M = max({0} ∪ {1 + d(i) for i in H}).
```

Ordinary LRU keeps the most recent distinct IDs in order. Each access moves
its ID to the front and drops any excess at the back. Just before `i`, its
ID has rank `1 + d(i)`. A capacity `L` hits exactly when this rank is at most
`L`. First occurrences miss both caches. Hence `M` suffices, and when `M > 0`
a maximizing position witnesses failure for every smaller capacity.

Empty lists change nothing. An empty stream or any stream with no delayed
hits has `M = 0`, meaning caching can be disabled. For example, with `K = 1`,
`[a,b]`, `[]`, `[a]` has a repeat but no delayed hit. A positive-capacity
requirement gives `max(1, M)`. A floor of `K` gives `max(K, M)`.

## Why the peak bound is tight

For each list let `C` be its incoming delayed IDs and `B` its distinct request
IDs. Let `P` be the maximum size of `C ∪ B`, or zero for no lists. At entry,
`C` consists of the last `K` distinct IDs so far, or all if fewer exist.
This holds by induction. An omitted ID that stays untouched still has at
least `K` more recent IDs, and a touched ID takes its new place in the order.
Trimming therefore restores exactly the ordinary `K`-entry boundary.

A delayed hit is either a repeat within this list or an incoming ID. In the
first case all intervening IDs are in `B`. In the second, those before entry
are more recent than the hit ID and thus in `C`, and the rest are in `B`.
Including the hit ID gives `1 + d(i) ≤ |C ∪ B|`. Thus **`M ≤ P`**. An ordinary
LRU with `P` slots can have extra hits and performs at most as many evaluations.

For any peak `p ≥ 1`, request `p` distinct IDs once, splitting them after
the first `min(K, p)` IDs. Append the very first ID to the second list.
It survives the boundary and hits after all `p − 1` other IDs. Both `M`
and `P` equal `p`. Conversely, one list starting with `a, a` followed by
arbitrarily many new IDs needs only one permanent slot.

Hit counts alone can disagree with hit preservation. With `K = 1` and lists
`[a,b]`, `[a,b,c,a]`, both delayed eviction and ordinary capacity two hit
twice. Only delayed eviction hits the final `a`, so `M = 3`.

## Reproduce

Run `python3 -B check.py` with Python 3.10 or later. `threshold(batches, k)`
returns `(M, P, witness)` using last-use positions for the IDs still held.
The witness is a zero-based flattened index or `None`. This is a diagnostic
for a given stream. The capacity may be unknown when processing starts.

The independent check covers 63,602 stream and capacity combinations. It
observes `functools.lru_cache` at every capacity from
zero through the distinct count and simulates delayed eviction with
`OrderedDict`. It covers all equality patterns through six requests, all
cuts between requests, and variants with inserted empty lists. It checks
`K` through one above the distinct count, plus examples including 16 and 64.
The guarantee concerns hit positions and evaluator calls only. Byte usage,
retention time and elapsed time can differ.
