# Index a prefix on its second scan

An ordered search can reuse work even when **every request has a different
key**. Index positions as they are visited for the second time. Two integers
identify all qualifying positions. One unusually deep request creates no
index entries on its own.

## Contract and rule

`TwoTouch(rows, key, limit=None).find(wanted)` returns the first zero-based
position with `key(rows[i]) == wanted`, or −1. Use an immutable random-access
sequence, a pure total projection, and stable hashable keys with reflexive,
hash-consistent equality. Calls are sequential. Replace the engine when the
data or projection changes. A nonnegative integer limit caps the eligible
prefix at K rows, defaulting to N, the sequence length. Zero disables indexing.

Keep the largest and second largest direct scan depths so far, clipped to K
and padded with zeros. Call them A and B. Store the earliest position of each
key in rows [0,B). Probe this table only when B is positive. A miss requires up to two scans.

1. Scan [B,A), inserting each scanned key with `setdefault` before testing it.
2. If still unmatched, continue from A with an ordinary scan and no inserts.
3. Advance B to the end of the revisited part and A to the furthest eligible
   position reached so far.

A table hit would have stopped a direct scan within B, leaving both maxima
unchanged. A miss that stops inside [B,A) advances only B. Reaching A makes
the previous A the new B. This proves the invariant by induction, including
ties, misses and clipping. Insertion order preserves the first duplicate.
There is no per-row frequency counter, second pass or stored query history.

## A tight bound for an explicit cost model

Charge one unit per row projection (including a scan's equality test), one
per dictionary update attempt including duplicates, and one per lookup.
The experiment counts all three. Setup of the adaptive engine needs an empty
table and constant metadata. Outside these units, each request has O(1)
control and scalar maintenance. At most B distinct key/index pairs survive.
Hashing, resizing, key sizes, allocation and interpreter overhead affect
elapsed time. The bound concerns operation counts.

For q ≥ 2 and K ≥ 1, let d be each direct depth, counting a miss as N.
Sort the clipped depths y = min(d,K) in descending order **for analysis
only**. A and B are the first two. Put T = Σ(d − y), the uncached tail work.

* Each eligible row is scanned once if reached and once more if revisited.
  Actual counts are A+B+T projections, B insert attempts and q−2 probes.
  Thus C = A+2B+T+q−2.
* A fixed nonempty prefix m ≤ K built up front costs
  F(m) = 2m + q + T + Σ max(y−m,0). Its two deepest queries alone give
  F(m) ≥ A+B+q+T. Equality holds at **m = B**. The online rule therefore
  ends with an optimal fixed nonempty prefix length after every such history.
* Direct work D = Σd ≥ A+B+T+q−2 since all other y are at least one.
  For OPT = min(D, min F), both choices cost at least C−B ≥ 2B.
  Consequently **C ≤ OPT+B ≤ OPT+K and C ≤ 3 OPT / 2**. With fewer than
  two calls or K = 0, C = D. Two equal full-depth scans with K = N give
  3N versus 2N, attaining the factor. Bounds sum across independent tables.

The comparison allows hindsight over every fixed prefix and direct search.
It excludes other representations such as caching just the requested keys.
Break-even against direct search occurs when Σ(y−1) over the remaining
q−2 depths equals B. For scan, update and probe prices s, u, p, choose the
adaptive method on cost grounds when s times the sum of those remaining y
exceeds uB + p(q−2) plus extra control costs. This is a diagnostic, independent
of the online decisions. Expensive hashes or very short scans can favor direct
search. Set K from a tolerable additive loss and memory budget. A small K
also leaves repeated tail searches expensive.

## Counterexample and replay

A global rule can wait until scans above the cost of one probe have paid
for a whole index. Let N = r², r ≥ 2, and request r distinct columns at
depths r+1 through 2r. Direct work is (3r²+r)/2. The rule never reaches
its 2N threshold. Answer memoization also sees no repeated keys. The
second-scan rule costs 7r−4, so the global rule's ratio grows without bound.

Run `python3 -B experiment.py` and `python3 -B check.py` here with CPython
3.10+. The demo compares complete ordered results against direct search.
It separates setup projections, scan projections, insertion attempts, lookups
and retained entries. The table gives unit totals, with the adaptive counts
also shown individually as projections + updates + probes.

| Case | N | q | Direct | Memo | Eager | Global credit | Adaptive |
|---|---:|---:|---:|---:|---:|---:|---:|
| Case-folded columns | 4096 | 64 | 6176 | 6304 | 8256 | 6176 | 255+127+62 = 444 |
| Same, K = 32 | 4096 | 64 | 6176 | 6304 | 4256 | 4349 | 4192+32+62 = 4286 |
| RGB palette encoding | 256 | 512 | 66032 | 33784 | 1024 | 1552 | 512+256+510 = 1278 |
| Event trace, one miss then early hits | 4096 | 128 | 4412 | 4239 | 8320 | 4412 | 4100+4+126 = 4230 |
| First event only | 4096 | 128 | 128 | 130 | 8320 | 128 | 2+1+126 = 129 |
| Two missing events | 4096 | 2 | 8192 | 8196 | 8194 | 8192 | 8192+4096+0 = 12288 |
| Same, K = 32 | 4096 | 2 | 8192 | 8196 | 8194 | 8192 | 8192+32+0 = 8224 |
| Distinct absent codes | 4096 | 32 | 131072 | 131136 | 8224 | 20509 | 8192+4096+30 = 12318 |
| Same absent code repeated | 4096 | 32 | 131072 | 4129 | 8224 | 20509 | 8192+4096+30 = 12318 |

The memo baseline retains one answer per distinct request, including misses.
The last two rows show why key repetition matters when choosing it. Eager
indexing wins on the palette. The cap applies to the prefix methods only.
The separate check enumerates 26,739 small history and cap combinations,
including empty data, duplicates and falsey keys, and independently tries
every fixed prefix for the nontrivial bound.

## Prior ideas

Ski rental supplies the rent-versus-buy framing. Query-driven database
indexing and database cracking build access structures incrementally.
Second-reference cache admission uses evidence of reuse. Here, ordered
scans let two depths encode that evidence for all rows simultaneously.
No novelty claim is intended.
