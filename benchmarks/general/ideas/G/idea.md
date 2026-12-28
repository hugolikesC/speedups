# Use the last results as an index for overlapping ranges

A script that renders two excerpts from a file can reuse their shared lines as soon as the second request arrives. If rows have stable integer positions, two endpoints locate a whole run of reusable answers. The script can keep the tuple it already returned. This avoids a preparatory input pass, key extraction, hashing and table construction.

`WindowMap` implements this for short sequences of range requests. It caches at most two intervals under one shared budget. **If the first two requests together cover at most the budget in distinct positions, the first three requests evaluate each distinct position exactly once.** The third request can be arbitrarily wider. This is a count of calls to the supplied function. Elapsed time was not measured.

## Contract and use

```python
from experiment import WindowMap

lines = ("  Monday", "  Tuesday", "  Wednesday", "  Thursday")
render = WindowMap(lambda i: lines[i].strip().upper(), capacity=3)
assert render(0, 2) == ("MONDAY", "TUESDAY")
assert render(1, 3) == ("TUESDAY", "WEDNESDAY")
assert render(0, 4) == ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY")
```

Each call returns the value of `tuple(map(at, range(lo, hi)))` in order. Endpoints are ordinary integers and the output must fit in memory. Empty and reversed ranges return `()`. The nonnegative integer `capacity` counts result slots. Zero disables retention.

The function must be total, pure and fixed for the lifetime of the cached data. Results must be immutable and safe to share by value. Identity, call side effects and freshness cannot matter. Use serial, non-reentrant calls. Start another instance for different settings or data, or call `clear()` before reusing an instance after a source change. Failed computations leave the saved pages unchanged. A worker that raises `StopIteration` violates the contract and later gaps may run before detection.

Positions must already be meaningful to the application. Building line offsets for a stream or snapshotting mutable input would be additional work. The examples start with a tuple of 96 lines, 8,192 packed 16-bit audio samples, or eight recurrence rules. All methods receive the same inputs, worker and ordered requests.

## How it works

1. Check at most two saved intervals. A complete match returns the existing tuple. A contained range needs just its final slice. On a cold or disjoint call use the direct map.
2. For a partial match, feed at most three gaps and two saved runs into a single tuple builder. Use the right interval from its start wherever two overlap. An iterator can skip a short prefix. If that prefix is longer than the run, index the tuple directly. No temporary slices of the runs are needed for assembly.
3. A request wider than the budget can read saved answers without admitting its result. Otherwise, on a fill prefer the new reply and try to retain one old interval that contributes positions outside it. Discard fully covered intervals. If only the union fits, keep the longer tuple and copy the shorter tuple's unique end. This is one extra slice of references, at most the length of the current request. Payloads are shared.
4. Reuse gives the preferred page one second chance. On the next disjoint, eligible fill it stays first if both pages fit. If they cannot fit together, skip admission once. In either case the chance is spent. There is no lookahead, training run or workload classifier.

The cache starts empty. Its pages never contain one another. Containment returns before insertion, covered pages are dropped, and trimming produces disjoint intervals. Thus the page with the later start also has the later end. Cutting the first at the second's start covers their intersection exactly once. Every gap is evaluated in increasing order, so each call invokes `at` exactly on the requested positions outside the saved union.

For the three-request guarantee, the first reply fits. The second either lies inside it, covers it, fits alongside it, or shares a boundary region that can be trimmed to fit. Disjoint first and second requests have no previous hit to protect. The cache therefore holds their entire union before request three. The third computes only new positions. This attains the black-box lower bound since an unqueried position could have any answer. Further requests inside that union require no new evaluations either, provided no intervening fill displaces it.

## Reproduction

Run with Python 3.10 or later and the standard library.

```sh
python3 -B experiment.py
python3 -B check.py
```

Each run starts cold with a budget of 96 retained result slots. The demonstration compares every returned tuple. `whole` is a least-recently-used cache of exact range replies with as many entries as fit. `item` is `functools.lru_cache` on integer positions. `guard` is an item LRU that reads hits but declines insertions during oversized scans. The diagnostic distinct count uses a set outside the tested methods.

| Application or stress case | Requests | Direct calls | Whole | Item | Guard | Window | Window calls in order |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Escaped HTML excerpts | 4 | 152 | 152 | 68 | 68 | 68 | 40, 28, 0, 0 |
| Audio preview, overview and selection | 4 | 386 | 386 | 352 | 258 | 258 | 48, 208, 2, 0 |
| Rotating duty roster | 5 | 175 | 175 | 168 | 168 | 127 | 42, 0, 42, 42, 1 |
| Alternating overlapping audio clips | 4 | 256 | 256 | 80 | 80 | 80 | 64, 16, 0, 0 |
| Three small pages in a cycle | 6 | 48 | 24 | 24 | 24 | 48 | 8, 8, 8, 8, 8, 8 |
| Change of working set | 4 | 194 | 134 | 120 | 120 | 180 | 60, 0, 60, 60 |

The excerpt worker produced 5,303 UTF-8 bytes versus 11,855 directly. Audio preview unpacked 8,256 samples versus 12,352. The guarded item cache matched those two callback counts. It performed 152 and 386 item lookups. The range method inspected 5 and 3 interval records plus one retention check each. These operations have different costs. For audio the guarded item cache peaked at 50 slots and the range method at 96.

The roster evaluated 1,016 recurrence rules versus 1,400 directly. Turning off the second chance raised its worker calls from 127 to 168, but reduced the change-of-working-set case from 180 to 120. In the latter case the old and new pages cannot fit together. Protecting the old one forces a second evaluation of the new one.

Two alternating 64-frame clips have 80 distinct positions. Retaining one 16-slot edge reduced 112 evaluations without trimming to 80 with trimming. The final exact hit also avoided rebuilding a 64-element output tuple.

## Costs and limits

- Construction stores four fields. Search and admission inspect at most two records each for a nonempty request. Position arithmetic depends on integer size. The cache never hashes or compares the worker, its input records or its results.
- `work` counts worker calls. `bytes` totals top-level byte results produced by those calls. `probe` counts cache queries for the controls and interval records examined for the window. `keep` counts attempts to pair pages. `add` and `drop` count installed and removed entries. `retire` counts slots in displaced entries. LRU hits also update recency.
- `peak` counts resident slots after calls, including duplicated positions. `cells` counts logical slots in newly built output tuples. `trim` counts additional cache slice slots. `iter` and `get` count reused positions streamed or indexed during joins. `skip` counts prefix positions stepped past. Contained slices contribute to `cells` directly. These counts omit internal allocator traffic. Dropping the last reference to an old tuple may release every element. The budget excludes the source, callable, payload sizes, in-flight results and caller-held replies.
- Break-even requires avoided worker cost to exceed setup, lookup, maintenance and the change in output assembly cost. A single six-row request, a 192-row forward scan, and three requests of 97 rows each saved zero calls. On `cheap`, 144 input tuple lookups plus 48 cached tuple lookups replaced 192 input lookups. Direct slicing is simpler. Use `direct` for a known one-pass job or cheap worker. Prefer an item cache for sparse revisits to many pages.

`check.py` checks 8,640 cold triples, including 4,128 meeting the union condition, 3,200 seeded requests, large signed offsets, failure recovery, opaque values, retained replies, and policy controls. The design draws on memoization, range caches, overlapping-window reuse and second-chance replacement. No novelty or universal speed claim is intended.
