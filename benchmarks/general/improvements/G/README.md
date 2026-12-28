# Share completed windows in a batch of overlapping requests

Two consumers can request exactly the same part of a larger window. Sharing
row conversions still leaves the cost of building both tuples. When replies
are immutable, a single tuple can serve every occurrence of that window.

For example, on a source of 128 rows, `(8, 120)` and `(-120, -8)` both ask
for 112 rows. If another consumer requests the whole source, convert its
128 rows once, extract the 112 entries once, and put the same extracted
tuple in both output positions. This also applies to a time series viewer
where several panels request the same period of calibrated sensor readings
and one panel requests a longer overview.

## How the work is shared

The implementation combines the sorted interval sweep from **Convert
overlapping slices once** with the disjoint path, sample and dictionary
lookup from **Reuse by position and by value**. The additional step is to
make complete normalized windows the units of planning and materialization.

1. Directly serve disjoint, ordered, nonempty requests with ordinary
   in-range integer bounds. In the general path use Python slice semantics
   for omitted, negative or clipped bounds. All empty windows share `()`.
2. Insert window pairs into a dictionary in request order. Sort only the
   distinct nonempty pairs. Sweep from left to right and extend the current
   span whenever the next start precedes its end. Touching spans stay
   separate. If the sweep proves every request disjoint, use input order.
3. Convert each span in turn. If a span has just one distinct window, its
   converted tuple is the answer. Otherwise slice it once per distinct
   window and store the tuples in the original dictionary.
4. Updating a dictionary value preserves its insertion position. With no
   duplicates or empty windows its values already give the result order.
   Otherwise a multi-key lookup restores all repetitions and empty tuples.

The sweep is exact because overlapping intervals extend a contiguous
covered prefix. Once a start reaches or passes its end, no later start
can fill a gap or cross back over that boundary. Every nonempty request is
therefore contained in one span, and no gap is converted. Subtracting the
span start preserves the requested positions. Equal normalized windows
select the same positions in the same order. All results may be shared
because rows and replies are immutable and conversion is total, pure and
independent of position. Equal hashable rows must be interchangeable.

## Value reuse and packet decoding

The first probe takes up to 16 positions at the front of the first span
and fills up to 32 from the back of the span sequence without overlap.
A sample of at least eight with at most three quarters distinct values
enables a per-call dictionary. If a full sample fails this test, up to 16
spaced positions in the middle remaining span get a separate test. This
can detect a uniform interior between distinct headers and trailers.

For batches with no empty windows, the first probe sees the same positions
as **Reuse by position and by value**. Both use request order for disjoint
windows and sorted merged spans otherwise. Removing duplicate bounds
cannot change the union or its overlap components. A positive first probe
is always honored. The extra test can only reduce the number of converted
rows on such batches. Empty windows may change the sample order.

For packets without value reuse, the implementation joins each span's
fixed-width records and calls `Struct.iter_unpack` once. Every record has
exactly 12 bytes with the same little-endian layout, so the decoder's
boundaries coincide with the original records. This specialization trades
individual unpack calls for a buffer copy. It does not remove any fields
or records from the output.

## Work and limitations

Let q count requests, m distinct nonempty windows, u covered positions,
d distinct covered values and p the sum of lengths of distinct windows
strictly smaller than their spans. With ordinary constant-cost indices
and expected constant-time hashing, planning costs O(q + m log m).
Ordered disjoint requests need a linear scan. Conversion processes u rows
or performs u dictionary lookups and converts d rows. Hashing long values,
expansion of long strings and packet copying have their own costs.

The outer answer still has q entries. In addition to the u block entries,
proper subwindows require p tuple entries. This bound excludes complete
spans, which can reuse their block tuples. Repeating a proper window of
length w an additional r times saves r times w partial-slice entries.
The plan needs O(q) storage, plus temporary space proportional to the
largest span and up to d cached values. All tables belong to one call.

The checks compare complete replies and nested types against direct
conversion. Run `check.py` under Python 3.10 or later with `trial.py` and
`competitor.py` as its two arguments. The table counts rows converted,
including individual records decoded inside a batch. Each pair gives
seeds 1 and 2.

| Input | Direct | Strong | Overlap sweep | Position and value | Shared windows |
| --- | ---: | ---: | ---: | ---: | ---: |
| Excerpts | 3120 / 3120 | 389 / 390 | 389 / 390 | 389 / 390 | 389 / 390 |
| Packet clips | 8359 / 8559 | 2886 / 2864 | 779 / 792 | 779 / 792 | 779 / 792 |
| Print crops | 14785 / 14784 | 7634 / 7597 | 847 / 846 | 847 / 846 | 847 / 846 |
| Forms | 800 / 800 | 12 / 12 | 800 / 800 | 12 / 12 | 12 / 12 |

Every window was distinct in these eight batches. No partial slices were
saved, and the closest rival already reached the distinct-value count.
Each packet batch used three decoder calls and copied 9348 or 9504 bytes.
Planning, sampling and copying can cost more than they save, especially
for cheap conversions and many short, distinct windows.

Three additional examples illustrate the tradeoffs.

* In 120 requests for four distinct windows, the overlap sweep and the
  position and value method each need 9792 entries in proper subwindows.
  Sharing those windows requires 296. All three convert 128 rows and
  return the same 12864 logical row entries. The partial counts follow
  from window lengths and exclude full spans.
* With 96 identical rows between two distinct 16-row ends, the interior
  probe reduces conversions from 128 to 33 against the position and value
  method. Dictionary lookup still touches all 128 positions.
* In a batch of four disjoint sections, all 512 repeated rows lie in the
  second section. Both sampling methods miss them and convert 640 rows.
  The strong control memoizes by value and converts 129. Conversely a
  repetitive sample can retain a large dictionary for mostly unique data.

These are work counts. They establish no elapsed-time advantage.
