# Rolling windows under a stronger control

The useful condition is that few cuts can be window endpoints. For n bins
and minimum width a, all starts lie in 0 through n−a and all ends in a
through n. The submitted approach exploits this for several exact reductions.
It transfers to aligned offline ranges with a shared interior, including
maxima where subtraction is unavailable.

The competitor preserves width order and shares immutable rows on duplicate
widths. It challenges the reduction separately for each operation.

- **Lines.** Remove unreachable cuts, then compute one newline prefix table
  over the remaining intervals. Subtract prefix entries at the renumbered
  endpoints. Every character belongs to one counted interval.
- **Stock.** For wide queries, sum the original tuple once and subtract the
  omitted prefix and suffix. Index individual events only on those tails.
  This avoids copying the middle but scans the tails twice. Short windows
  use ordinary prefix totals sampled once per cut.
- **Peak.** As a wide window slides, the left maximum can only fall and the
  right maximum can only rise. Binary search finds their single crossover.
  Concatenating two slices emits the row in order, even across ties. Short
  windows use a monotone deque over bin maxima.

**Main risk.** A single narrow width can eliminate the common interval for
the entire queue. Even with wide windows, every answer must be emitted.
For h = n+1−a the peak crossover uses O(log(h+1)) comparisons per distinct
width after building two tables, but slicing still copies a linear number
of references per row. The deque fallback visits every bin for each distinct
width. Event-level stock indexing can use substantial space for very large
edge bins. Wall-clock comparisons remain open.

Run `python3 -B check.py /path/to/trial.py` with the reference implementation.
The checks compare all ordered values and plain types for both seeds, empty
bins, uneven cuts, repeated widths, signed values and peak ties.
