# How long do two range replies prevent repeated work?

**A niche optimization for expensive range reads.** The three-request guarantee for `WindowMap` holds. Even when all views overlap and their union would leave space to spare, later requests can make its call count arbitrarily large relative to evaluating each position once. Keeping disjoint runs fixes that case. A change of view can reverse the advantage.

## Where the guarantee ends

Each request returns `tuple(map(at, range(lo, hi)))` in order. Use an existing integer index, a fixed pure total worker, immutable shareable answers and serial, non-reentrant calls. Clear on source changes. Identity and side effects cannot matter. The budget `C` counts retained result slots between calls.

From cold, if the first two ranges cover at most `C` positions, the first fits. The second is contained, replaces a covered page, fits beside it or fits after trimming overlap. No earlier hit can block the first disjoint fill. Their union survives. Request three evaluates just the gaps, even if much wider. Conversely, a larger union leaves some position absent. A singleton request there forces a repeat. This assumes independent black-box answers, no encoding of extra answers in metadata and no access to the caller's saved replies.

**One slot beyond the condition** can lose the entire saving. Request `[0,C)`, `[C,C+1)` and `[1,C)` for `C ≥ 2`. WindowMap discards the first page and makes `2C` calls. Item LRU evicts only position zero and makes `C+1`.

**Even without pressure**, set `C = 6m`. Repeat four views of width `3m` starting at `0, m, 2m, m`. They share `m` positions and cover `5m`. Two overlapping replies occupy all `6m` slots. Each return to the middle promotes it, leaving one outer edge missing at the next turn. For `r ≥ 1` cycles WindowMap makes `(2r+3)m` calls, against `5m` for a cache retaining the union and `12rm` directly.

## Keep disjoint runs

`RunMap` finds the first intersecting or later run by binary search. It assembles old intersections and new gaps in order before changing the cache. On a fill, it keeps runs straddling either boundary and replaces fully covered runs with the middle of the new reply. This adds exactly the missing positions. It clips excess from the more distant end, removing only positions outside the reply. An oversized reply fills an underfull cache with its first `C` entries or leaves a full cache alone.

A disjoint miss into a full cache can force a large slice. If trimming the first victim alone would leave a slice longer than the reply, the guard defers insertion unless this miss overlaps the last deferred range. A refusal updates two endpoints. Ordinary admission clears them.

After `D` distinct positions since reset, the cache holds `min(C,D)` distinct positions. This follows by induction from the exact increase, clipping and deferral only when full. Through the first request that exceeds the cumulative budget, each distinct position is evaluated once. On any single next request at most `max(0,D-C)` previously seen positions require reevaluation. If their span fits in one reply, requesting that span forces at least this many repeats for any cache under the model. A dictionary pinning the first `C` distinct positions also attains this bound. Ranges offer fewer lookups on long runs and can reuse whole output tuples.

## Cold comparisons

The entries count actual worker calls. Each cache starts empty with a budget of 96 slots. Tag uses an array indexed modulo 96 with full integer tags. LRU uses `functools.lru_cache` on positions. Pin never evicts. Window and Runs denote `WindowMap` and the guarded `RunMap`.

| Trace | Requests | Direct | Tag | LRU | Pin | Window | Runs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tile pan | 16 | 768 | 80 | 80 | 80 | 176 | 80 |
| Tiles joined by wide view | 4 | 208 | 104 | 104 | 104 | 112 | 104 |
| JSON labels at conflicting tags | 6 | 144 | 144 | 48 | 48 | 48 | 48 |
| Freight quotes one slot over | 3 | 192 | 97 | 97 | 97 | 192 | 97 |
| Quotes near | 4 | 240 | 176 | 192 | 192 | 192 | 144 |
| Quotes far | 4 | 240 | 208 | 144 | 192 | 192 | 240 |
| Quote preview | 5 | 167 | 68 | 68 | 68 | 91 | 68 |
| Return to outer tiles | 7 | 336 | 144 | 144 | 240 | 144 | 336 |
| Repeat tile view | 5 | 320 | 96 | 96 | 96 | 96 | 96 |
| Eight new quotes | 9 | 104 | 104 | 104 | 104 | 104 | 104 |
| One new quote repeated | 4 | 99 | 97 | 97 | 99 | 97 | 98 |
| Forward JSON scan | 6 | 192 | 192 | 192 | 192 | 192 | 192 |
| Descending singletons and readback | 97 | 192 | 96 | 96 | 96 | 190 | 96 |

- **Pan** decodes independent 32×32 grayscale tiles. Window produces 180,224 decoded bytes, Runs 81,920 and Direct 786,432. Window builds 432 output cells, probes 29 intervals and tries eight pairings. RunMap builds 624 cells, probes 55 intervals and copies 48 cache references. Tag probes 768 positions.
- **Near** requests `[64,160)`, `[0,48)`, `[64,112)`, `[0,48)`. RunMap saves the nearer half with eight probes, two end inspections and 48 copied references. It scores 1,152 freight rates against 1,536 for Window and LRU. Change just request three to `[112,160)` and LRU scores 1,152 against 1,920 for Runs.
- **Return** begins in the middle, then alternates sides. With `C = 4m` and width `2m`, start at `3m` then repeat starts `0, 6m`. RunMap evicts the opposite outside view, retaining the unused middle. For `r ≥ 1` pairs, RunMap makes `(4r+2)m` calls and Window makes `6m`. On Repeat both decode 96 tiles, but Window builds 128 output cells against 320 for Runs.
- On **eight new quotes**, the guard avoids 732 slice slots compared with `raw`, the unguarded variant. A repeated singleton costs one extra evaluation and still copies 95 slots. Descending insertions shift 4,560 run records. Prefer item caching for many fragments and direct evaluation on a known forward scan.

## Costs and checks

The fixture prepares 192 compressed tiles, 192 JSON rows and eight rates once for all methods. Indexing a stream would cost extra. Every quote checks all eight rates with integer arithmetic. A domain-specific tariff table could replace that worker. Tag initializes 96 slots. Other caches start with constant state. With `p` runs, search costs `O(log(p+1))` plus intersecting runs and a boundary check. A fill may shift `O(p)` records and copy `O(C)` references. Window searches at most two records. Avoided worker cost must pay for discovery, assembly and maintenance. These are work counts for familiar caching techniques. No timing or novelty claim is made.

The script reports `calls`, new output `cells`, slot `setup` and record or item `probe` counts. `keep` counts pair attempts or end inspections. `add` and `drop` count entries. `retire` counts displaced slots. Item additions write one value reference each. Range additions use existing answers or write `copy` slice slots. `move` counts shifted list records, `skip` prefix iteration, `touch` LRU hits, `defer` refusals and `prev` tests of previous bounds. `peak` and `parts` count resident slots and range records after calls. Before clipping, the run list can represent up to `2C` slots. Metadata, payload sizes, temporary and caller-held replies, verification and allocator traffic are separate.

Use Python 3.10+ with its standard library. The first command stands alone. The second also loads `experiment.py` from a trusted source directory.

```sh
python3 -B independent.py
python3 -B independent.py ./window-source
```

Each range implementation passed 16,384 four-request traces using six nonempty ranges over three positions, one empty range, one reversed range and capacities zero through three. Both range caches also passed 2,880 seeded requests, scaled opposing families, huge signed offsets, opaque payloads, failed workers and reset. Checks compare callback gaps, ordered tuples, residency and saved replies after eviction and clearing. Among 6,608 traces whose first three requests fit by union, Window made repeat calls on request four in 20 cases and Runs in zero. These counts describe the enumeration only.
