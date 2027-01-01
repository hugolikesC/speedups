# Flat interval storage and shared cycle products

`candidate.make(base, items, scan, join, identity, width=128, states=1)` creates an independent evaluator. It implements `query`, `repeat`, `replace` and `clear` for valid inputs. The base class is unused. Scans receive nonempty tuples at their original offsets. Results must be immutable, scanning must respect ordered concatenation and the associative join must have the supplied identity. The evaluator omits input validation and reentry checks.

## Editable ranges

For n items, choose a power of two B near the requested page count. Boundary i is floor(i n / B). Every leaf has the same depth and every page of a nonempty input holds data. An edit copies only its page on first write. The original tuple can keep replaced objects alive until all pages have copies.

The tree uses two flat vectors. In the single-state case each node holds a bare contribution and one validity byte. For example, after a whole read, one edit and another whole read on 4,096 items of width 32, the original index holds 255 node keys and 255 answer pairs. Here the tree has 256 reference slots and 256 tag bytes including slot zero. This excludes the contributions, edited data, answer caches and container overhead.

Whole reads repair changed leaves in one queue. Appended parents run after all their children. Identical immutable objects stop propagation. Partial reads can retire those paths and fill just the needed nodes. With multiple states each node keeps one incoming state and its result. Edits invalidate its ancestor path. Alternating states can evict useful work.

On sustained partial reads before edits, the engine can halve wide pages to reduce raw edge scans. Single-state ranges repeatedly crossing the same binary split can earn a table of left suffixes and right prefixes. Each product grows outward in order. Two covered ends need just one interior join. Tables reserve at most 2B contributions in total and the first change retires them. Exact range answers have a separate 512-entry limit.

## Repeated positions

A fixed position induces a deterministic graph on states. Short requests use lazy doubling. For long requests the evaluator follows one path until it finds a known route, a cycle or the request ends. For each cycle it chooses one origin. Each reachable start can then take its ordered approach to the origin, whole turns and a final prefix. Only complete turns share powers across rotations. A request too short to reach the origin uses doubling.

For a cold count c at least both 16 and the state count S, this costs O(S + log c) scan and join calls, even when join depends on order. A long chain without a repeat can require every step. The engine bounds exact answers per start and per cycle, and resets repetition storage before a new nonempty request if the previous row count exceeds max(4096, 8S). Large contributions can still dominate memory.

## Reproduce

Use Python 3.10 or later with a trusted copy of the reference module.

```sh
python3 -B check.py PATH_TO_INTERVAL_PY
```

Each triple counts scanner calls, positions supplied and join calls in one fresh engine, including the first answer. These counts omit indexing, object management and callback costs. An early-exit scan may visit only part of its input.

| Requests | Original | Candidate |
| --- | --- | --- |
| One cold whole read | 1 / 4096 / 0 | 128 / 4096 / 127 |
| Whole read then 32 single edits with reads | 160 / 9184 / 344 | 160 / 5120 / 189 |
| 256 ranges through a common split then an edit and read | 542 / 39954 / 1555 | 566 / 22098 / 941 |
| 12 starting states on a 97-state cycle | 97 / 97 / 3795 | 97 / 97 / 281 |

The first three examples find the first eligible item among 4,096 positions. The first two use width 32 and the range example uses 128. The last composes ordered affine maps over 1,000,000,000,023 visits per start. A single cold whole read pays for the entire tree and gets no reuse.
