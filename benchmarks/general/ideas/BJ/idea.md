# Reuse ordered work across edits without copying cache keys

A piece table already says which immutable source interval each part of an
edited document came from. Use that information twice. First, test an entire
interval for reuse in constant space. Second, on overlapping visits, cache
only the transitions actually taken on a bounded window of source pages.
Inserting a character can shift every downstream output position without
changing any downstream source coordinate.

## Contract

Make one `Memo(scan, zero, join)` for a fixed computation. Wrap each immutable
random-access buffer once with its `source(data)`. Reuse the returned handle
unchanged in half-open spans `(handle, lo, hi)`. An input is
`(initial_state, tuple_of_spans)`, with valid indices. An answer is
`(final_state, combined_value)`. Calls are independent. The direct baseline
accepts exactly the same spans and ignores the label.

`scan(data, lo, hi, state)` is pure. It returns the outgoing state and the
value contributed by those items. Splitting at any point, feeding the first
outgoing state into the second scan, then joining their values in order must
equal a single scan. Empty scans preserve state and contribute the identity.
Join must be associative. Commutativity and invertibility are unnecessary.
Use immutable, bounded-size states and contributions with exact state equality
and no references back to buffers. Aggregate integer widths can grow with the
answer. Keep all query-dependent context in the state. An unrecorded absolute
position, mutable data or changing configuration invalidates reuse.

Three examples implement these rules.

* Text counts CR, LF and CRLF breaks, carrying the previous-CR bit across cuts.
* Inventory clamps stock to 0 through 100 and sums unfilled demand. Two
  withdrawals may have the same final stock as one and a different loss.
* A plotting path combines quarter-turns and forward moves. Each segment gives
  its relative displacement and final turn. Rotate the next displacement by
  the previous turn before adding. Turning left then advancing moves north.
  Advancing then turning left moves east.

## Admission, eviction and correctness

Each wrapper has a fresh identity label with a round-robin lane number.
No cache entry holds the source. There are L lanes with one trial interval
and one resident window of up to W pages each. Defaults are L = 4, W = 32
and B = 64 items per page. All three settings must be positive integers.

1. Find full pages by rounding inwards in source coordinates. With none,
   scan the span directly. For a resident overlap, use that intersection
   and scan the left and right fringes directly, each in at most one call.
2. Otherwise remember just the label and full-page interval, and scan once.
   An overlapping trial on the same label admits the first W pages of the
   intersection, or fewer if shorter. A resident with a recent hit gets
   one reprieve, clears its recent bit and leaves the challenger on trial.
   Admission replaces the whole resident window. One-off scans cannot evict it.
3. A window fills on admission. Each page stores one triple of incoming
   state, outgoing state and contribution. Replace it on state mismatch.
   After an already populated intersection of at least two pages has zero
   hits, skip splitting for the next three resident overlaps in that lane
   unless replaced. This is a heuristic, and can skip useful hits too.

A hit identifies exactly the same immutable buffer by label identity, the
same page by offset and the same incoming state by equality. Purity gives
the same outgoing state and value. Induction over the ordered fragments
therefore gives the direct answer, including across different segmentations.
The implementation never sorts or deduplicates spans. Every occurrence
contributes, including repeated, overlapping and reordered spans.

## Costs and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
on Python 3.10+. The comparison builds the span stream once and compares every
full reply. Both methods receive existing spans. Turning fresh flattened
snapshots into shared pieces would be additional work outside this contract.
The demo creates a label and handle per source. The direct method needs
neither. There are no content hashes or copied input elements in either
execution path. Constructing a fresh 64-item slice for each of 719 probes
would copy 46,016 references. That is a hypothetical key cost.

Each row covers **24 requests**. Calls count scan invocations. Direct joins
equal direct calls. Cached joins equal cached calls plus hits. All examples
use one item visit per scanned element. These are counts, with no timing claim.

| Stream | Spans | Direct visits | Cached visits | Calls direct / cached | Hits / probes | Cached joins |
|---|---:|---:|---:|---:|---:|---:|
| Text edits | 62 | 50,076 | 6,108 | 62 / 96 | 687 / 719 | 783 |
| Stock edits | 62 | 50,081 | 7,649 | 62 / 120 | 663 / 719 | 783 |
| Path edits | 62 | 50,071 | 6,103 | 62 / 96 | 687 / 719 | 783 |
| Fresh buffers | 24 | 49,152 | 49,152 | 24 / 24 | 0 / 0 | 24 |
| Drifting stock | 24 | 49,152 | 49,152 | 24 / 241 | 0 / 224 | 241 |
| Alternating pairs | 24 | 49,152 | 49,152 | 24 / 396 | 0 / 384 | 396 |
| Hot buffer interleaved with pairs | 24 | 49,152 | 28,672 | 24 / 45 | 320 / 352 | 365 |
| Four times the window | 24 | 196,608 | 151,552 | 24 / 56 | 704 / 736 | 760 |
| Short fragments | 1,536 | 49,152 | 49,152 | 1,536 / 1,536 | 0 / 0 | 1,536 |

The edits start with three complete reads, then insert, delete, rotate
and duplicate intervals at varying offsets. Each edited stream uses two
labels, 53 eligible spans, one trial, one admission and 32 initialized slots.
Stock replaces 24 populated rows on input-state conflicts. The other two
replace none. The single-lane stress streams use equal-valued buffers where
different labels still require separate work.

With N logical items, F spans, P probes, H hits and A slots allocated,
the sample kernels visit exactly N − BH items and write P − H rows.
Owner checks equal eligible spans, trial checks equal trials plus reprieves
plus admissions, and state comparisons equal P − A. The program also reports
slot releases, pauses and evictions. Initialization costs O(L), each wrapper
O(1). Scanning and maintenance take O(F + N − BH + P + A + released slots)
under constant-size operations. A single eviction may release W rows.
Live cache space is O(LW + L), independent of edit history, plus at most
one temporary replacement array of W cells and the running answer.
Caller-held sources, input spans and saved answers are separate.

For stock edits, skipping 42,432 visits pays only if their cost exceeds
58 extra scan calls, 721 extra joins, 719 probes, 56 writes, span handling
and the setup and admission above. Cheap kernels or expensive joins can
lose. Fresh scans still pay bookkeeping. Changing stock every request
prevents every hit despite identical pages. Pausing 16 overlaps keeps that
case to 241 calls versus 737 with the same first trial and no pause.
Alternating two reads per conflicting source causes 12 admissions and 11
evictions with zero hits. Six reprieves preserve the resident in the hot
case. A tiny first overlap can also pin too small a window. Use the direct
runner for known one-pass data or workloads without stable source identity.

## Prior work

This combines familiar piece-table coordinates, memoization of state
transitions, ordered monoid folds, two-touch cache admission and second-chance
replacement. The experiment tests their interaction under edits and bounded
storage. It makes no priority or novelty claim.
