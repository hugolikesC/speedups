# Factoring ordered reductions at reusable boundaries

`candidate.make` accepts the trusted interval interface. Each instance starts
empty and owns its caches. The engine chooses boundaries using positions,
incoming states and edit locations. It needs the split law, an associative
ordered join, a two-sided identity and pure callbacks. Items and contributions
are opaque. It never needs to undo a contribution.

## Three places to reuse a boundary

**Repeated item.** The next state at one fixed index is a function on a
finite set. Follow it until the request ends, an old route is reached or
a state repeats. Choose that repeated state as the cycle anchor. For each
discovered state, store the ordered reduction up to the anchor. For the
cycle, store reductions from the anchor to each possible final position.

A long walk now has a head, complete tours and a tail. Different starting
states enter the same tour at the same boundary, so they share one set of
powers even when joining in the opposite order would change the answer.
For example, on a cycle A, B, C with anchor A, eight visits starting at B
consume B C followed by two A B C tours. Walks ending before the anchor use
individual cached transitions. Every scan of an item keeps its original
offset.

Each nonzero hexadecimal digit of the tour count selects a repeated product
of whole tours. Build missing products from powers of two and retain the
last multiple of sixteen tours for nearby counts. At most sixteen digit
products contribute to a 63-bit count. With S states and count C, a cold
walk needs O(min(S, C) + log(C + 1)) work in transitions and joins. Each
state needs at most one singleton scan while that index stays cached.

**Overlapping ranges.** With one state, long ranges sharing the same highest
differing bit of their first and last positions and the same higher bits
cross a common cut. Store left and right reductions ending or starting at
that cut. Binary search finds the nearest contained reduction on each side.
Scan just the missing extensions, prepending on the left and appending on
the right. An inward move across a gap larger than one block leaves a
midpoint checkpoint. A crossing lookup uses at most four scans and five
joins. Insertion into sorted endpoint lists can shift many references.

**Edited range.** Keep a partition for one recent long single-state range.
The first sparse repair isolates the median dirty block. Its clean flanks
each need only one scan. Repeated changes in that block then need one scan
and at most two joins. Elsewhere, split affected gaps on demand, halving
them when the pivot is near an edge. Rescan a region when at least one
third of its blocks are dirty. A work list visits affected children and
rejoins parents in reverse visitation order. The tree has linear space in
the number of blocks. A cold repair can still scan the entire range.

## Costs and limitations

Short and multistate ranges use direct scans on exact-cache misses. In
particular, overlapping multistate ranges can lose substantial reuse.
The engine clears its range cache and checkpoints after 2,048 distinct
misses or on a write. Edits also retire affected repetition tables. Bulk
writes can discard the partition. A clear retains only current data and
constructor settings. The first edit copies the backing tuple to a list.

At most 256 item indices retain repetition data, each with up to 256 exact
replies, O(S) state records and at most 63 powers and 240 digit products
per discovered cycle. These bounds count references. Long materialized
contributions can make storage and joins expensive. Other costs include
slicing, state discovery, sorting dirty blocks and releasing caches.

## Replay

Run `python3 -B check.py /path/to/interval.py`. The checks compare ordered
opaque results, absolute offsets, interleaved edits, identity cases, cache
clears, saved answers and large noncommuting products. The following
counts include cold calls. Each triple gives scan calls, positions passed
to scans and join calls. They exclude internal bookkeeping.

| Stream | Requests | Reference | Candidate |
|---|---:|---:|---:|
| One cycle, 31 starting states | 31 | 31 / 31 / 3604 | 31 / 31 / 232 |
| One edited block | 25 | 152 / 8928 / 288 | 27 / 8928 / 48 |
| Expanding intervals | 96 | 205 / 4064 / 438 | 191 / 1182 / 283 |
| Contracting intervals | 96 | 199 / 3872 / 514 | 193 / 4576 / 283 |
| Edit moves one block each time | 25 | 152 / 8928 / 288 | 40 / 12960 / 163 |

The array streams use 4,096 items and width 32. Moving edits repeatedly
open new gaps. In that stream fewer callback invocations come with 4,032
additional scanned positions. Expensive scans can outweigh avoided joins.
