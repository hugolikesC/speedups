# Repairing binary reports and verifying compact record keys

`improved(payload)` maps a sequence of complete binary snapshots to ordered
tuples of immutable answers. A record must have fixed width and its answer
must depend only on its own bytes and the current option. Duplicates retain
their positions. All state lives inside one job.

Consider 257 departure signs with delay flags changing at rows 0, 16, 32
and so on through 256. Both ends change. The middle contains 240 intact
signs. The implementation finds the 17 changes, edits a private list and
takes a tuple snapshot. Earlier replies keep their original answers.

## Repairing a report

Like `strong`, the method remembers the last snapshot and report for each
option. Equal snapshots reuse the tuple. The 32-row block method in
`optimized` compares raw bytes before decoding. Here, bisection at each
edge finds exact matching spans. Each comparison tests only part of the
unresolved interval. The slice lengths form a decreasing geometric sum.

For a resize, let the old and new row counts be m and n. New row i has the
same distance from the end as old row i + m − n. A matching suffix therefore
preserves that sequence of answers. The suffix search excludes the established
prefix in both snapshots. A single insertion or deletion often needs just
one suffix test. Replacing the middle of the private list also shifts the
surviving suffix. This list avoids converting every prior tuple back to a
list, at the cost of retaining one more array of references per active option.

For equal lengths, a clean interior between the two changed ends permits
decoding just those ends. Other spans up to 16 rows are decoded in full.
For wider spans, the code borrows the integer exclusive-or idea from
`competitor`. It translates the differing bytes to ones and equal bytes to
zeros, preserving the full byte length. This permits any number of edits.

Starting with a known changed row, search after it for the first run of
w zeros, where w is the record width. Round the start of the run **up** to
a record boundary. Every row before that boundary in the current batch
has changed. A clean row there would have supplied an earlier run of w
zeros. A run straddling two changed records proves neither one clean.
Resume the search for a one at the rounded boundary and start the next
batch at the row containing that one. This skips only verified clean rows.

## Reordered records

The raw carton dictionary in `competitor` suggests another opportunity.
On any layout with at least 128 rows, the first snapshot for an option can
qualify for dictionary encoding if at most 24 of its first 48 records are
distinct. The implementation collects complete raw records in batches of
512 and abandons the attempt above 256 distinct records. It tries one byte
column, then the exclusive-or of two columns, as a unique key for every
distinct record. If neither works, normal decoding takes over.

For example, the byte pairs (0, 0), (0, 1), (2, 0) and (2, 1) yield four
distinct keys. Each column alone has just two values. The first frame
pays for discovery and one rule evaluation per distinct record. Later
frames must pass two checks before a table lookup can supply a reply.

1. Every key must belong to the original dictionary.
2. For every byte position, translating the keys back to that column must
   reproduce the incoming bytes exactly. A single directly selected column
   already agrees by construction. A two-column key requires all columns.

These checks prove complete record equality even if a new row shares an
old key. A failed check retires the dictionary and falls back to the last
complete report or a fresh decode. Successful checks use `itemgetter` to
gather answers in order, with explicit handling for zero and one row.

The application-specific shortcuts are separate. Departure offsets wrap
every 1,440 minutes. Nonpositive density always leaves the unsigned carton
mass in control. As in `competitor`, a signal with identical bytes and a
new zero point can translate both extrema by the old zero minus the new one.

## Work and limits

For fixed widths, repair scans or copies O(nw) bytes for equal lengths,
including comparison slices and any difference mask. A wide scattered edit
decodes exactly the k changed rows with at most k batches. Resizing can move
a full list suffix. Tiny tables with fewer than 16 rows on either side can
take a full decode. A fresh tuple still needs n references.

Dictionary setup takes expected O(nw + d w² + 256w) work for d distinct
records, including hashing, key trials and translation tables. It stores
O(256w) table bytes plus answers. Subsequent checks take O(nw) work and
the gather needs O(n) temporary references. Successful verification avoids
individual record decoding and dictionary probes on the reordered frame.
A repetitive prefix followed by diverse rows can waste setup. Alternating
single-byte edits can make many small batches more expensive than one full
decode. A single new record can invalidate an otherwise useful dictionary.
No general reduction in total asymptotic work follows for full snapshots.

The same methods could update a graphics editor's tile previews from packed
tile descriptors. Local painting changes a few descriptors. Rearranging a
palette of repeated tiles changes their order. The renderer must include
the active palette version in the option. Neighbour-dependent shading would
break the independent-row assumption.

## Checks

Run `python3 -B check.py TRIAL.py COMPETITOR.py` with two inspected, trusted
source files. An independent field decoder checks all five implementations,
including exact types, ordering and retained replies. The checks cover 48
jobs with 75,424 row occurrences per implementation, plus 729 small gap
patterns. The latter verify the exact rows passed to the scatter decoder.

The counted pass on the supplied seeds 1 and 2 includes first frames.
One input to a rule means one record decoded into its numeric fields.

| Stream | Row occurrences processed by `direct` | Rule inputs to `improved` |
| --- | ---: | ---: |
| Departure corrections | 6,480 | 831 |
| Carton insertions and deletions | 9,099 | 1,081 |
| Signal corrections | 8,620 | 894 |
| Reordered cartons | 8,720 | 42 |
| Total | 32,919 | 2,848 |

The accompanying review of `competitor` reports 2,861 decoded rows on these
same jobs. The margin is only 13 rows. The rule counts exclude raw dictionary
construction, byte comparisons, mask generation, 862 translated signal pairs
and report assembly. They cannot establish an elapsed-time advantage.

In the 257-sign example, the counted rule sees 257 initial rows and 17
updates. The eight-row peeling limit in `competitor` leaves a span wider
than 16, forcing a second full decode. The row cache in `optimized` also
limits formatting to 17 updates, while decoding all 257 rows again.

A separate check reorders four records across eight frames of 256 rows
for each layout. The dictionary evaluates four records in each job.
The carton dictionary in `competitor` also evaluates four records, with
2,048 word lookups. The two other layouts exercise its full decoder on
each permutation. The cost of verifying every column limits the benefit
for cheap rules.
