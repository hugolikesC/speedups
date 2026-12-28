# Buy only the missing positions on a repeat

A compulsory equality scan can answer a second question cheaply. Given the
first and last hits and their total count, how much of the next scan is
still uncertain? Spend a small posting budget only on that uncertainty.

## Contract

`Selector().select(keys, target, visit)` returns the same list as
`[visit(i) for i, key in enumerate(keys) if key == target]`. Keep one
selector across requests. Supply a plain immutable tuple of integer labels
and a plain integer target (64-bit labels suffice). Calls are sequential,
with a total, non-reentrant visitor. Its argument is a row ordinal. The
visitor runs anew for every match in order, including duplicates. A return
value of `None` is an ordinary output. No results or visitors are cached.

The exact tuple object defines the label namespace and order. A different
tuple clears both tables even for equal content. This handles recycling a
numeric label for another group. Row IDs and payloads can change every call
if the grouping column stays aligned. A caller needing a translation to
stable labels must include that cost. Rebuilding the column every call
prevents reuse. The selector holds a strong reference to the current input
until replacement or `clear()`.

Examples include dispatch by event topic with current subscriber handles,
rendering a selected layer with current object transforms, and aggregating
invoice lines by account with today's prices. Each requires an existing
ordered grouping column. Use a direct loop for a single pass.

## Decision and invariant

1. On a miss, scan all N labels and learn first, last and count m during
   output. Keep up to eight such records in arrival order. A second request
   while resident moves the record into four active slots with least recently
   used replacement. One-off requests cannot evict active records.
2. Empty, contiguous and two-point sets need no further tests. For a
   nonempty interval of length m, every position must match. Otherwise
   the two endpoints are certain. Only W = last − first − 1 interior
   positions can contain the K = m − 2 remaining hits.
3. For K positive in a gapped interval, scan just those W labels. On
   promotion only, append matching interior ordinals during this scan if
   K ≤ 16 and W ≥ 3K + 8. There is no separate build pass or oversize list
   to discard. Declined records keep using the interval until eviction.
   A stored list contains exactly the interior hits in increasing order.
   Visiting first, interior and last therefore preserves the direct order.

The threshold is a policy assumption. Relative to scanning the interval,
let t be cost per label test, r per posting read, w per write, f per release
and B fixed build overhead. For h **later** hits before eviction, buying
breaks even when h(Wt − Kr) ≥ B + K(w + f), with positive savings per hit.
The rule uses one possible later hit, unit costs and an illustrative B of 8.
These are tunable weights, not measured conversion rates. If reuse is known
in advance, collecting on the first scan can save the second scan. No online
policy can guarantee another hit after a purchase.

## Accounting and replay

Run `python3 -B experiment.py` and `python3 -B check.py` here (Python 3.10+).
The first checks every output list against a direct scan with changing public
IDs and values. The middle variant sets the interior cap to zero. Numbers
below are label comparisons, excluding dictionary internals. The output
column counts visitor calls and results **per method**. Each input has
4096 rows. W/R counts interior ordinal writes and reads.

| Trace | Queries | Outputs | Direct | Bounds only | With postings | W/R |
|---|---:|---:|---:|---:|---:|---:|
| sparse | 32 | 160 | 131072 | 131010 | 8190 | 3/90 |
| mixed | 96 | 336 | 393216 | 204754 | 114686 | 3/66 |
| one-off | 64 | 64 | 262144 | 262144 | 262144 | 0/0 |
| relabel | 16 | 80 | 65536 | 65536 | 65536 | 0/0 |
| cluster | 12 | 168 | 49152 | 4239 | 4239 | 0/0 |
| striped | 12 | 24576 | 49152 | 49119 | 49119 | 0/0 |
| stop-at-two | 2 | 10 | 8192 | 8190 | 8190 | 3/0 |
| pairs | 32 | 128 | 131072 | 130800 | 130800 | 32/0 |

There is no preprocessing beyond empty tables. Each call checks tuple
identity and probes the active table. A hit refreshes recency. Otherwise
there is one recent-table pop attempt and one admission. The program
reports first and interior tests, first-scan match updates, promotions,
hits, evictions, cleared records, builds, releases and peak live postings.
Dictionary operations have expected constant cost with bounded keys. Even
with collisions the tables have fixed capacity. At rest there are at most
12 records and 64 interior ordinals plus the shared column. Allow a temporary
record, container overhead, diagnostic counters and O(m) output storage.

In mixed, three repeated labels compete with 24 singletons among 4086
distinct labels. There are 96 active probes, 66 refreshes, 30 recent probes,
27 new records, 37 match updates, 3 promotions, 16 evictions and 11 records
cleared. One build writes three positions, reads them 66 times in total and
releases three. The trace needs 110592 first tests plus 4094 interior tests.

One-off and relabeled columns pay bookkeeping for no comparison savings.
The cluster fails the cost gate (W = 13, K = 12). Alternating stripes
exceed the cap and still require nearly all comparisons and many outputs.
Pairs fund 16 unused builds. A larger recurring set can also displace hot
entries. Comparison counts alone establish no elapsed-time improvement.

Related techniques include inverted lists, min/max pruning, adaptive
indexing, and probationary admission in 2Q. The useful combination here is
a per-label span with an exact advance count of the additional postings
needed. No novelty claim is intended.
