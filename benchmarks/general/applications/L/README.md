# Held parcels across loading manifests

A dispatcher checks a loading manifest before each departure. The desk needs the number of completed rows, the count of held parcels and the first and last rows to inspect. Each report stands alone, including the first one.

## Inputs

`cases(seed)` supplies four successive byte snapshots. Each wave adds 800 to 899 synthetic parcels. Rows are ordered by route and parcel number. They contain a parcel number, route, loading door, weight in grams and status. The depot assigns 32 routes to eight doors.

Parcels marked `LOAD` depart. Those marked `WAIT` or `HOLD` retain their identifiers and routing details for another review. The status draw at each review gives about 86 percent loading, 12 percent waiting and 2 percent holds. Most rows therefore turn over between snapshots. No edit offsets are available.

## Report and merge rule

`scan(data)` returns `(rows, holds, first, last, head, tail)`. Count each line feed as one completed row, even after an empty line. A hold has the exact byte suffix `|HOLD\n` including that line feed. Row numbers start at one. Both positions are zero if there are no holds. The last two fields retain up to five bytes from either end for joining fragments.

Other bytes are opaque. There is no text decoding, validation of the other fields or conversion of line endings. An unterminated row contributes nothing to the counts. For example, joining `b"A|LOAD\nB|HO"` with `b"LD\nC|WAIT"` yields two completed rows and one hold, on row two.

`merge(a, b)` adds the counts and offsets right-hand row numbers by the completed rows on the left. A six-byte marker split at the join must lie within the two five-byte edges. Neither edge alone can contain it. The marker cannot overlap itself because its opening pipe occurs only once. At most one marker crosses the join, and it finishes on the first line feed of the right fragment. Rebuilding the outer edges produces exactly the summary of the concatenation, so any grouping in the original order gives the same result.

## Manual control and checks

`special().apply(data)` uses native byte searches for the outer hold markers. It counts additional holds between them and counts line feeds in disjoint ranges. It retains no earlier data. Work is linear in the snapshot length with constant auxiliary space. Extensive reuse of an unchanged manifest could favor a different strategy.

Run `python3 -B -bb check.py` with Python 3.10+ and the standard library. Tests use an independent line splitter, unaligned cuts, arbitrary binary content, empty fragments, different merge orders, separate instances and retained replies.
