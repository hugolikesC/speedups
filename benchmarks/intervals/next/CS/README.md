# Reusing ordered interval products at shared boundaries

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
returns an independent evaluator for valid calls to `query`, `repeat`,
`replace` and `clear`. The base class is accepted for interface compatibility.
The implementation uses only positions, edits, lengths and integer scanner
states to decide where to split work.

A reusable piece has fixed input positions and a known incoming state.
Its outgoing state feeds the next piece. Contributions are joined in
traversal order. This requires pure deterministic scans on immutable data
with the interval split law and an associative join with a two-sided
identity. It needs no inverse or equality test on contributions.

## Where the boundaries come from

* **Overlapping reads.** Long misses initially scan directly. Once their
  total length exceeds the array length, a one-state scanner can use a
  lazy disjoint sparse table. The highest differing bit of the first and
  last whole block numbers identifies a split. Grow suffixes leftward
  and prefixes rightward from that split only as requested. Each arm
  length selects an exact product. The covered interior takes at most
  one join after construction, plus at most two joins for partial edges.
  For multiple states, nearby requests can share an aligned middle only
  when the left scan delivers the same entry state.
* **Repeated reads after edits.** Keep the unchanged parts on either side
  of a small edited window. The prefix fixes the entry state. Reuse the
  suffix only if the window still delivers the required state. Inside a
  stable window this costs one window scan and at most two joins on a
  suffix hit. For scattered sparse changes to a one-state range, switch
  to flat arrays of pairwise products, updating each affected parent once.
  Dense edits can fall back to a direct scan.
* **Repeated steps.** At one fixed index, follow the deterministic state
  transitions until the request ends, a known path is reached or a state
  recurs. Choose one boundary per cycle. Store the ordered product from
  each discovered state to that boundary and the prefixes around the
  cycle. A long request uses its path to the boundary, powers of one
  whole lap and a final prefix. Starting at a different cycle position
  never licenses rotating a product. Short requests can walk cached
  steps. For S states and count C, cold work is O(min(S,C) + log(C+1))
  with compact contributions and ordinary dictionary costs.

The first edit copies the tuple to a list. Replacements commit in order
and invalidate affected step paths, exact replies and the sparse table.
The latest range tracks changed positions for repair. Clearing keeps the
current items. There are at most 1,024 exact entries and 512 per edge
cache. With B blocks the disjoint table uses O(B log(B+1)) entries. Its
block width is at least the bit length of the array size. Step caches
reset before a new miss after reaching max(2,048, 2S) steps, with at most
S extra steps from one call. Each cycle keeps at most 63 powers and 32
lap totals. These are entry counts. Large materialized contributions can
dominate memory and copying costs.

## Checks and tradeoffs

Run `python3 -B check.py /path/to/interval.py` with the trusted reference
module. Checks cover opaque items, noncommutative contributions, offsets,
branching state paths, empty ranges, duplicate writes, cleared caches,
interleaved engines, saved replies and counts through 2⁶³−1.

The following deterministic counts compare the reference with the
candidate, including cold work. Each pair is reference / candidate.
The array has 4,096 items and the supplied width is 64.

| Requests | Scan calls | Positions scanned | Join calls |
|---|---:|---:|---:|
| 256 ranges spanning one split | 65 / 257 | 8,192 / 8,192 | 1,596 / 509 |
| 49 whole reads including 48 local edits | 112 / 51 | 11,200 / 8,991 | 345 / 96 |
| One repetition of length 2⁵⁰ + 19 on a 31-state cycle | 31 / 31 | 31 / 31 | 1,429 / 114 |
| 16 sliding ranges with three states | 217 / 34 | 17,680 / 17,680 | 321 / 30 |
| Two reads, stopping just after admission | 65 / 257 | 8,190 / 8,190 | 63 / 255 |

The final case pays to build products it never reuses. Rapidly moving
edits, short runs, changing entry states and cheap callbacks can also
make the extra bookkeeping unproductive. Counts exclude Python dispatch,
allocation and cleanup, so they do not establish elapsed-time performance.
