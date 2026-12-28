# Share replies after filtering overlapping ranges

Two different source ranges can ask for the same output. Suppose a page of
orders contains voids at both ends. Moving either end through the voids leaves
the export unchanged. The same situation occurs between successive events in
a signal. This batch implementation identifies those equal slices before
constructing the replies. It compares integer boundaries, so even a large
reply needs no hashing or content comparison.

## What is shared

The original *Transform overlapping ranges once* method sorts distinct
requests and transforms each connected group. The *Overlapping transform
requests* competitor also joins some nearby groups and uses native byte
translations, interleaved color planes and a packed threshold test. This
implementation retains range grouping and those byte operations. It adds
output interval reuse, chooses the resolution of the boundary index and
packs separated strips together without transforming the gaps.

For a group starting at L, define R(x) as the amount emitted from L up to x,
excluding x. The output for [a, b) is exactly [R(a), R(b)) in the group's
transformed sequence. Each record emits a fixed sequence independent of
the request, possibly empty. Concatenation preserves record order, which
proves the slice rule. For events R counts event indices strictly below x
in the group. A lower bound search gives that count. An empty interval
always gets the correctly typed empty result.

Starts are processed in increasing order, so R(a) cannot decrease. Once
it advances, no later request can reuse the previous left boundary. Keep
the most recent reply for this left boundary and build a dictionary only
if a second distinct nonempty right boundary occurs. Right boundaries can
return in any order. A matching pair of ranks guarantees the same reply
even when the original windows differ. Different ranks can also contain
equal data and need not share. The input order and repeats are restored
from the original request keys. All shared outputs are immutable.

## Choosing the index

For d distinct nonempty requests over a connected strip of n source items,
there are at most 2d distinct requested boundaries. Splitting at these
boundaries makes each answer a concatenation of whole cells.

* If 2d² is at most n, encode each cell once, drop empty cells and
  use the number of nonempty cells as the rank. This is a strictly increasing
  relabeling of the distinct byte boundaries. Direct joins visit at most
  d times (2d minus 1) cell references over all answers before sharing.
* Otherwise, if 8d is at most n, concatenate the cells into one buffer and
  retain only cumulative byte lengths at requested cuts. This bounds the
  extra copy to one buffer and avoids long reference lists for each answer.
* Denser requests use the usual cumulative length per row. Here n is less
  than 8d. A lone window can be encoded directly.

Thus the boundary index for variable output uses O(d) entries in every
case. Encoded rows, cell contents, source slices and join temporaries still
cost space. CSV uses the original decimal conversion. Cell encoding skips
void rows and can use byte deletion to eliminate empty codebook entries.
A map emitting zero or one byte can translate and delete in one pass.

## Fixed strides and event context

For fixed strides, concatenate just the requested source strips. A strip
beginning at L with s preceding compact items maps position x to
(s + x - L) times the stride. Each plane can be translated once across all
strips. This also works for uniform byte codebooks. The lane implementation
is limited to widths through eight, and small inputs can use direct joins.

For threshold events, each strip starts with its actual predecessor. Index
zero can only supply context. Translation gives one zero or one per byte.
Shifting the little-endian integer right by eight bits and intersecting
with its original complement tests for a low sample followed by a high one.
The byte spanning each artificial seam is excluded. Within a strip, the
mask starts at the first eligible absolute position. Sparse masks use
successive native searches for a one. Denser masks use iterator compression.
The density heuristic includes seam bits, which can affect the choice of
algorithm without changing any index.

For uppercase requests averaging at most 64 bytes, the unsorted path follows
the competitor's choice between whole-source conversion and separate short
slices. The volume test limits repeated work even when many long requests
are identical. The constants for dispatch are heuristics.

## Work and counterexamples

For Q requests, D distinct windows and U covered positions, planning uses
expected O(Q + D log D) work including endpoint sorting. For a fixed byte
alphabet, add O(U) for source processing, the cost of conversion, and the
total length of distinct projected intervals materialized within groups.
Event projection also takes O(D log(E + 2)) for at most E events in a
group. Returning Q references is unavoidable. The short text path does
O(Q) work under its volume bound. All planning is local to a single call.

The following counts are for the constructed checks. The first three
compare proper interior slices in one connected group. The original
indexed method and the competitor slice once per distinct source range.
The exterior sentinels keep these slices strictly inside the packed result.

| Case | Separate interior slices | Shared interior slice |
|---|---:|---:|
| Expansion | 128 × 3,072 bytes | 3,072 bytes |
| Sales | 128 × 6,144 bytes | 6,144 bytes |
| Events | 127 × 512 index references | 512 index references |

These are logical slice lengths. They exclude the common packed transform,
outer replies, allocation overhead and result references. The checks also
verify object reuse for these interiors. With many distinct starts in a
deleted margin and a long retained center, the avoided slice volume can
grow as the product of the margin length and the center length.

* Four overlapping requests over 4,096 items use eight requested cuts
  and seven cells. Both indexed alternatives build 4,097 offsets.
* For 48 RGB strips of width 64 separated by 96 unused pixels, both byte
  implementations translate 3,072 pixels per channel. Compaction reduces
  144 translation calls to three and introduces an extra input join.
* For the same strips with four eligible rises, the competitor feeds 3,071
  candidate positions through compression. Sparse search uses four hits
  and 48 terminating misses. Mask creation and scanning still cost linear work.

There is no universal reduction. A dense export with no repeated output
intervals pays for rank checks with no saved copies. One-byte isolated
requests can favor direct reads. Short text incurs an extra volume scan.
Packing separated strips can raise peak temporary space from the largest
strip to the entire union. No elapsed-time advantage is inferred.

A log viewer could use the same method to page through a filtered archive
with overlapping searches. A fixed inclusion rule and stable per-entry
rendering suffice. Context that resets at each requested start, such as
page-local numbering, breaks the slice proof. Mutable replies would also
require a separate ownership policy.

Run check.py with the original trial.py and challenger competitor.py as
its two arguments. It compares complete ordered replies and nested types
for both visible seeds, synthetic boundaries, interleaved queries, plan
transitions and unfavorable workloads.
