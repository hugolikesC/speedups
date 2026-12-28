# Reuse both sides of a correction in a moving record window

A display shows 100 rows. A refresh drops the first two, corrects a value
halfway down the list and appends two new rows. The old window no longer
has a complete suffix matching the new prefix. Yet 50 rows before the
correction and 47 after it are unchanged. The mapper can take both groups
from the previous answer and process just three new records.

## Contract and prior methods

`improved(payload)` receives an operation and an ordered tuple of ASCII
byte snapshots. Each contains nonempty records separated by LF, with no
CR. Empty snapshots and a missing final LF are allowed. The result is a
tuple of tuples in input order, including every duplicate. An operation
must determine an immutable answer from one complete row. Position,
neighbors, time and external state must have no effect.

The original `optimized` uses verified suffix reuse with an exact row
cache. The independent `competitor` uses contiguous intervals over the
concatenated rows of a run and builds a dictionary after a discontinuity.
Both can reuse whole rows on a slide. An interior correction can force
both to split the entire new view and pass every record through a mapper
or dictionary. This version extends the interval method with two verified
spans around a gap and defers splitting the raw additions.

## How the intervals work

A missing final LF is added to each nonempty buffer. This makes an
extension of a field distinguishable from the append of another record.
A run consists of an already decoded prefix, raw pieces saved on slides
and a pending tail in the latest snapshot. Each view has a pair of row
indices in that sequence.

* An append extends the upper index by the number of new LFs. The latest
  buffer already contains all pending additions, so earlier tails need
  no copies. An exact repeat keeps both indices.
* For a slide, a short probe nominates a record boundary. The entire old
  suffix must equal the new prefix. Save the pending bytes from the old
  buffer, advance the lower index by the dropped LF count and extend the
  upper index by the appended LF count.
* At a break, join the pending pieces, decode once and slice the resulting
  tuple for each interval. The saved pieces supply every row that may have
  scrolled away before the last view. Each step therefore preserves the
  exact sequence represented by every earlier interval.

## Repairing a broken run

Search for a leading run in the old view and for the old ending in the
new view, where it may precede newly appended records. For each match,
try extending it in decreasing powers of two. A successful comparison
certifies every byte in the extension. A failure rules out that length
and all longer extensions from the same point. After the one-byte step
the match is maximal for that alignment.

Trim the leading match to its last LF. The trailing match must begin at
a row boundary in both buffers. If either start lies inside a record,
discard through the next LF. For example, an equal suffix might start at
the second digit of key 89 in one buffer and at key 9 in the other. Cap
the reverse search at the end of the verified leading span to keep the
two output ranges disjoint. LF counts now give exact slices of the prior
answer. Decode the gap, place the verified suffix after it, and leave the
appended tail for the next run. Even overlapping source slices are safe
because each destination contains exactly the certified records.

Probes are bounded to 256 bytes, plus an optional boundary LF. Duplicate
probes can hide a better alignment. If the verified spans cover less
than roughly one eighth of the shorter buffer, use a job-local dictionary
keyed by complete rows. Seed it from the last view on first use. Once it
exists, a missing leading probe skips the repair search. This can miss
suffix-only reuse. Later appends and slides can still form intervals.

## Work and limits

The check constructs 12 successive 100-row views as above for each of
orders, geometry and search. For each operation the initial 100 rows and
11 updates of three rows give **133 rows sent to the mapper for 1,200
output positions**. Both prior overlap methods send 1,200, including
cache hits. All three can compute the same 133 distinct row answers.
The saving here is splitting, hashing and looking up the unchanged rows.

For an extension limit of m positive bytes, at most one comparison per
binary digit of m is needed. The sum of attempted lengths is less than
2m in each direction. Bounded probes still require searches, and LF
counts, verification and temporary byte slices can all scale with view
size. Changed views can copy every output reference. The method reduces
row operations on suitable changes while retaining linear worst-case
work in the input bytes for overlap discovery. Row computation, dictionary
costs and output assembly are additional. These counts give no timing
guarantee.

Ordered appends or slides can already achieve the same mapper count with
contiguous intervals. Repeated shuffles can favor a simple row cache.
This method may probe in vain, split the last view again to seed its
index and retain all subsequently indexed rows. Long runs hold raw
fragments and a decoded tuple during assembly. Missing final LFs can
require whole-buffer copies. Duplicates before indexing may be decoded
repeatedly.

## Specialization and transfer

Order records have exactly four whitespace-separated integers. Before
indexing, a single split of the batch and groups of four fields suffice.
Geometry streams coordinate pairs through running extrema. Search keeps
the byte key and sorts the unique lowercase words. Only the first of
these decoding shortcuts relies on fixed record width in fields.

The same interval and repair logic could map a live build log to
highlighted diagnostics, provided every line carries all information
needed for its result. Multiline diagnostics with inherited context
would require independently decodable groups first.

Run `check.py` with the reviewed `trial.py` and `competitor.py` as its
two arguments. It compares complete answers and nested types in both
directions on seeds 1 and 2, checks retained replies and exhausts short
transitions over three records per operation. It also exercises optional
final LFs, colliding probes, long shared fields and resumed ordering.
