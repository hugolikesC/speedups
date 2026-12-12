# Use the request list already in hand

A frame brings a complete edit and an ordered list of requests. Only this
list is visible. When a full cache must make room, `PanelMap` first looks
for an entry with no use left in the list, breaking ties by least recent
use. If every resident appears again, it evicts the one needed farthest
in the future. It builds the next-use table only at the first full miss.
It never examines another frame or estimates which fields an unseen
calculation will read.

**Every individual LRU hit stays a hit.** For a fixed starting cache the
rule also minimizes calls within this frame, and it leaves the same entries
in the same recency order as LRU. These statements require a fixed positive
number of result slots, compulsory admission on a miss, no edits inside
the list and exact invalidation immediately after each effective edit.
The [proof](PROOF.md) explains why the guarantees survive input changes
and branching read paths. They concern evaluator calls. Planning, updating
dependencies and moving entries also take work.

## Use

Run in this folder with Python 3.10+ and the standard library.

```python
from lookahead import PanelMap

def quote(product, read):
    return read("price/" + product)

prices = {"price/A": 10, "price/B": 20, "price/C": 30}
cache = PanelMap(quote, prices, max_entries=2)
assert cache(["A", "B", "C", "A"]) == [10, 20, 30, 10]
assert cache.evaluations == 3
assert cache.update({"price/A": 11}) == 1
assert cache(["A"]) == [11]
```

Use `cache.update(edits)` followed by `cache(ids)` for each list, or
`list(cache.stream(iter(frames)))` to consume a journal. The standalone
`run(evaluate, initial, frames, max_entries=16)` returns the iterator.
The input and evaluator must meet the [read-only contract](../../PLAN.md).
Use a single caller. Each cached answer keeps all its distinct field
dependencies, including absent reads. Effective changes invalidate their
dependents even if a later edit restores the old value.

The counters are `evaluations`, `hits`, `evictions` and `invalidations`.
`residents` reports the IDs from oldest to newest between frames.
The cache bounds result count only. Field links and their byte size can
be large. Temporary planning storage is linear in the current list.

## How many calls did it save?

At 16 entries the panel rule used fewer calls than LRU in **44 of 48**
application and seed combinations and tied in the other four. The
[initial suite](RESULTS.md#initial-applications) went from 82,057 calls
to 71,055. The [retest suite](RESULTS.md#retest-applications) went from
44,267 to 37,833. All three of LRU, panel and the offline minimum agreed
at 256 entries on these streams.

One comparison also shows what the rule gives up. With `policy="mru"`
the same mapping evicts the most recently used entry and ignores the
remaining list. At 16 entries this alternative won 23 of 48 observations,
lost 20 and tied five. On the first tray stream it needed 200 calls to
the panel rule's 206. On the first meter chart it needed 432 against 344.
The panel rule optimizes the current list. A different final cache can be
better for a later list. The [two-slot example](PROOF.md#minimum-calls-given-the-starting-cache-and-this-frame)
shows both directions.

This follow-up used the opened applications and registered seeds of the
[budget study](../budget/README.md). Extra capacities around the tray,
meter and room list sizes illustrate transitions. Every method starts
cold. The LRU reference is the actual [TrackedMap](../../../../speedups/tracked.py)
with enough field links for every collection of K entries. The
[offline minimum](../H/PROOF.md) uses the entire history, one latest
result per ID, eager invalidation, fixed request order and compulsory
admission. Its tracing and planning passes are excluded.

## Reproduce and test

```sh
python3 -B check.py
PYTHONHASHSEED=280173 python3 -B counts.py --check
PYTHONHASHSEED=280173 python3 -B counts.py --csv > observations.csv
```

`check.py` independently enumerates eviction choices for 32,790 starting
cache and frame combinations. It checks optimum cost, individual hits
and final recency order. Another 2,560 generated frames exercise edits
and changing dependencies. `counts.py` checks output values and types,
records each call at its exact request position including duplicates,
checks hit inclusion against LRU and regenerates [the report](RESULTS.md).
Use `--check` for a byte-for-byte comparison or omit it to print Markdown.

## Prior work

The rule uses classical paging results. [Boyar, Favrholdt and Larsen,
§6 and Lemma 11](https://www.imada.sdu.dk/u/kslarsen/Papers/Resources/BFL07j/paper.pdf#page=23)
study LRU with lookahead. [Dorrigiv, Lemma 5.1](https://www.collectionscanada.gc.ca/obj/thesescanada/vol2/OWTU/TC-OWTU-5058.pdf#page=60)
compares its faults to LRU on each sequence. For complete traces,
[Lin and Reinhardt, §3](https://www.eecs.umich.edu/techreports/cse/2002/CSE-TR-447-02.pdf#page=6)
credit Puzak's 1985 work on hit containment. See also
[Figure 5.27](https://central.bac-lac.gc.ca/.item?app=Library&id=TC-QMM-61096&oclc_number=892978211&op=pdf#page=89).
Here the horizon ends at an explicit edit boundary. The implementation,
boundary argument and tests apply that setting to a cache of dynamically
discovered read dependencies. No priority claim is made.
