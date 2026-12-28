# Incremental panels from observed reads

A panel has a fixed list of jobs over an editable table. Each edit needs
the complete panel again in the original order. For example, an unavailable
product can stop a quote early. A bus reroute can change every later stop.
An opaque layer can hide later samples. Recording the keys actually read
covers these changes of control flow.

## Interface

`cases(seed)` supplies four immutable payloads. `label()` describes them
in the same order. Pass one payload to `direct`, `strong` or `optimized`.
Each call builds its own state and returns a tuple containing the initial
panel and one panel per edit, including unchanged panels.

A payload is `(kind, initial, jobs, edits)`. The last three fields are
tuples. The initial table contains key/value pairs with integer keys.
An edit sets one key to a value or removes it with `None`. A rename requires
an edit at each address. Each edit is observable. Jobs and values are
immutable.

- `quote` sums integer unit prices in cents times quantities for a cart
  of (product, quantity) pairs. Any missing product gives `None`.
- `trip` takes (start, hop limit). Each stop maps to (next stop, minutes).
  Return the last stop and total minutes at the limit or a missing link.
- `pixel` takes front-to-back layer keys mapped to (gray, opacity) pairs
  in 0..255. Start with 255 units of coverage left. For each present
  layer, use the nearest integer to remaining coverage times opacity
  divided by 255. Subtract those units and accumulate gray times units.
  Return the accumulated sum divided by 255 and rounded to the nearest
  integer, paired with the used coverage. This gives the result over
  black. The adverse job changes a shared front layer.

```python
from trial import optimized

cart = ((7, 2), (8, 1))
job = ('quote', ((7, 50),), (cart,), ((8, 20), (9, 70), (7, None)))
assert optimized(job) == ((None,), (120,), (120,), (None,))
```

## What changes between methods

All three process edits in order and skip equal writes. Direct recomputes
the panel. Strong memoizes each result and its current read set, including
absent keys. A union of all reads so far filters irrelevant edits.
On a possible hit, Strong tests each current set and recomputes only
affected jobs.

Optimized maps an observed key to an integer mask of output positions.
A changed key selects the jobs to rerun with a single dictionary lookup.
Their fresh reads add bits. Old bits may trigger extra evaluations. Before
partial refreshes would exceed twice the panel size since the last build,
clear the index and trace the entire current panel, including quiet jobs.
Both caches switch to direct computation after two successive full
invalidations, ignoring edits rejected by their filters.

Correctness requires a deterministic job with no hidden state. If its bit
is absent, the edited address was absent from its last read trace. Every
read therefore returns the same value and the job follows the same
branches. Missing reads must be recorded to notice later insertions.
Identical panels can safely share a tuple.

## Costs and limits

For N jobs, both caches initially trace all N. Strong can test N sets
per edit and retains the union of observed addresses. Optimized keeps at
most three panels' worth of traces in its index. With U distinct watched
keys and masks spanning W machine words, allow O(UW) index space and
O(W) per mask operation, including each traced read and selected bit.
An affected frame also copies N result references. An unaffected frame
needs one reference. Building the store, all refreshes, any full rebuild
and returned frames are included in each call.

The approach suits sparse edits and moderate panel widths. Shared edits,
frequent path changes or cheap jobs can make the bookkeeping a loss.
In the first three jobs, each edit has a two-thirds chance of targeting
the first address of a randomly chosen output. Other edits sample the
wider address space. Each method receives the same raw data.

Run `python3 -B check.py` in this directory on Python 3.10 or newer. It
checks both seeds, extra edit streams, duplicate jobs, cycles, deletion
and reinsertion, compaction, wide masks and saved frames.
