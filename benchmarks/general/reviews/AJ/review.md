# Transfer review of byte-table composition

**Verdict — a useful niche optimization.** The reviewed gate chose the minimum
pair of (result bytes, translation calls) among its two schedules on every
case. That claim survived. A third schedule reduced materialized bytes from
8,192 to 1,264 on a 256-byte batch, with 258 extra table inspections and
the same 47 translations. These are work counts. Python-level scans,
allocations and native translations have different costs.

## New application and challenge

The input records contain parcels' pickup addresses on a 16 × 16 grid.
One table groups them into 4 × 4 conveyor zones. Another 31 tables each
rotate one row or column of zones. The output gives the final zone of
every parcel in input order. Row and column moves do not generally commute.
This works for independent parcels. Capacity constraints, collisions or
intermediate tracking events would change the problem.

Let B count nonempty records, N count bytes, k count supplied tables and
U count distinct source symbols. All methods receive the same prebuilt
256k bytes of tables. They return B fresh mutable records totaling N bytes.
The reviewed schedules write kN bytes directly or N + 256(k−1) bytes
including setup. Their respective translation counts are kB and B+k−1.

The independent competitor `lazy` initializes 256 reference slots per
nonempty batch. It follows the ordered pipeline only on the first occurrence
of a symbol. It makes N cache reads, U stores, kU scalar stage lookups and
N appends. It therefore writes only N bytearray payload bytes, at the
expense of per-byte Python work. Four distinct inputs among 4,096 bytes
need 128 scalar stage lookups, versus 8,192 for all 256 symbols. Neither
method retains a cache after the call, so mutations cannot stale a key.

## Improvement for a narrow first-stage image

Let r = 1 + max(T₀). The second table is only indexed below r. Slice its
first r bytes, translate this short vector through all remaining tables,
pad to 256 once and translate T₀ with it. This produces the complete
composite because the padded entries are unreachable. Later tables can
output any byte. Only the first table needs a small numeric range.

For p = k−1, this path performs N + 256 + (p−1)r mapped bytes across
B+p translations. The slice and padding add two buffers totaling r+256
bytes. Total writes are N + 512 + pr. The method first obtains min(N,256)
using the nonempty-record lower bound, stopping when the threshold is
certain. It skips discovery when even r = 1 would fail, tests both
endpoints of T₀ before examining the entire table, and selects the short
path only when

    p × (min(N,256) − r) > 770.

The margin covers 512 setup bytes and up to 258 inspected positions on
a one-position-per-byte accounting convention. Separate counts follow.
A rejection adds at most 258 inspections. It uses no speculative table
construction. Each accepted call has two extra buffers relative to full
fusion. Length probes and interpreter work remain separate.

| Case | B / N / k | Direct bytes | Reviewed writes / calls | Prefix writes / calls | Length probes, reviewed / prefix | Extra inspections | Lazy stage reads / stores |
|---|---|---:|---:|---:|---:|---:|---:|
| Small | 4 / 64 / 32 | 2,048 | 2,048 / 128 | 1,072 / 35 | 4 / 4 | 258 | 2,048 / 64 |
| All addresses | 16 / 256 / 32 | 8,192 | 8,192 / 47 | 1,264 / 47 | 16 / 16 | 258 | 8,192 / 256 |
| Relabeled | 16 / 256 / 32 | 8,192 | 8,192 / 47 | 8,192 / 47 | 16 / 16 | 258 | 8,192 / 256 |
| Wide | 256 / 4,096 / 32 | 131,072 | 12,032 / 287 | 5,104 / 287 | 0 / 0 | 258 | 8,192 / 256 |
| Four addresses | 64 / 4,096 / 32 | 131,072 | 12,032 / 95 | 5,104 / 95 | 64 / 4 | 258 | 128 / 4 |
| Shallow | 255 / 255 / 2 | 510 | 510 / 510 | 510 / 510 | 255 / 255 | 0 | 510 / 255 |

**Adverse family.** Encode zone 7 as 255 and undo that encoding in the
first move. Every answer and the number of reachable zones stay identical
for any input. The prefix method now inspects 258 positions and falls back,
losing the entire benefit. For the shallow case both gates also spend 255
length probes to avoid one extra byte, foregoing a decrease from 510 to
256 translation calls. Allocation and call costs can reverse that decision.

## Reproduction

Run `python3 -B independent.py` alone, or append the directory containing
the inspected `experiment.py` to include the reviewed implementation.
The latter compares both its ordinary and metered paths to an independent
stage-by-stage oracle. The six reported batches and 588 boundary cases
check exact order, types, input preservation and work formulas. Five
additional calls per method reuse and mutate aliased records and tables,
swap stages and keep all 15 output buffers alive. Mutating a saved reply
must leave all others intact. Counts exclude fixture generation, test-only
repetitions, object headers, allocator growth and physical memory traffic.
