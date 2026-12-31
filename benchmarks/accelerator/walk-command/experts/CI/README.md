# Museum preview drift

A gallery spans at most 120 consecutive catalogue numbers plus 11 remaining clips. Its highlights repeat after at least five clips unless the entire guide is shorter. Brief previews run directly. When 131 times the query count is below the catalogue size, one reusable trace detects repeats. Low bytes distinguish clips within a gallery.

Larger batches index each reached clip once. A trail stores its distance to the tour, entry position and drift minus the prefix at entry. Add the entry position to the remaining steps. Division gives complete laps and the final position. Adding lap drift and the destination prefix to the stored adjustment restores the exact sum.

Prefixes fit signed 32 bits even at one million seconds per clip. Large lap products use arbitrary precision. With gallery size bounded, time and space are linear in clips plus requests.
