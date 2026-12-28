# Reusing interval sums while a view moves

`cases(seed)` supplies four jobs in the order described by `label()`. They
cover energy in audio frames, net sales over order lines, line feeds in
scrolling text and audio frames at scattered positions. The first and last
jobs use the same recordings to isolate the effect of request locality.

Each payload is `(operation, sources, queries)`. A query `(k, a, b)` selects
the half-open interval [a,b) of immutable source k, with zero-based indices
and valid bounds. Every implementation returns one tuple of exact integer
answers in request order. Empty intervals yield zero.

| Operation | Source | Contribution per item |
|---|---|---|
| `energy` | Tuple of signed samples | Squared sample |
| `sales` | Tuple of (units, unit cents, credit cents) rows | Units times price minus credit |
| `breaks` | Bytes | One for byte 10, otherwise zero |

For example, samples `(3, -4, 2, 5)` have energy 29 on [0,3).
Moving to [1,4) drops 9 and adds 25, giving 45.

## Three implementations

- `direct` scans each requested range. It uses native byte counts, mapped
  multiplication for audio and a loop over sales rows.
- `strong` compares total requested width with twice the total source size.
  Below or at that threshold it uses direct scans. Otherwise it builds
  cumulative sums for numeric data. For text it indexes full 512-byte page
  counts and scans partial pages with the native counter.
- `optimized` keeps 32 slots selected by the low bits of the source index,
  verifying the full index. Each stores one previous range and sum. A first
  conflicting access records a challenger. Another access by that challenger
  replaces the resident unless a different challenger intervened.

Widths below 32 skip caching. For a matching owner, an exact repeat returns
the saved sum. Otherwise let D be the sum of absolute endpoint movements.
When D saves at least 32 items over a full scan, add newly covered edge
intervals and subtract departed ones. This is exact by additivity. A larger
move refreshes the entire interval. If unprofitable same-owner revisits
outnumber useful ones by eight, the remaining queries go to `strong`.
These fixed thresholds are illustrative.

## Costs and limits

For Q queries of total width W over N items, direct scans submit W items.
Numeric indexing takes O(N + Q) work and O(N) auxiliary space. Text indexing
uses O(N / 512) counters plus source headers and scans at most two partial
pages per lookup. All paths materialize Q outputs. Numeric scans slice
tuples and copy references proportional to the scanned length. Text counts
use bounds without slicing. Before fallback, moving sums pay O(Q) control
work and at most W item visits with fixed cache space. Fallback also copies
the remaining query references and pays for the chosen control and its
temporary results.

Random seeks can waste earlier work before fallback. Many colliding sources
can prevent reuse. Tiny native scans can cost less than bookkeeping. The
method requires immutable sources and exact additive values. Floating-point
reassociation or counting patterns across item boundaries can change results.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
It checks both seeds, boundary and collision cases, fallback and saved
answers against a separate oracle. It reports source items only, with any
fallback shown separately and included in the optimized total. Rolling spans
come from counted calls. Index counts follow from page and source lengths.
