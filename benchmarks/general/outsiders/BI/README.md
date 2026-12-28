# Packet sizes for a two-mode label printer

This application uses BI job 2. A print driver estimates the data needed
for each horizontal band of a 128-pixel-wide monochrome label. A row of
pixels takes 16 bytes in literal mode. In run-length mode each run uses
one byte, with one color bit and seven bits for the length minus one.
Changing modes before a row costs two bytes. Mode persists across rows.
The estimates exclude framing, padding and printer command overhead
other than mode changes.

For a scanline with R runs the four transition costs are
`(16, R + 2, 18, R)` in row-major order, with literal mode first. The
payload supplies these costs directly. A query on a half-open range
returns the minimum byte counts for all four incoming and outgoing mode
pairs. Keeping both endpoints lets a driver join packets without assuming
a free mode change. An empty range returns `None`. A correction replaces
one scanline's costs and produces no reply.

## Traffic

* **Ordinary** compares packet heights of 16, 24, 32, 48 and 64 scanlines
  over a label containing margins, lettering and stippled artwork. Each
  candidate partitions the whole label into consecutive packets, including
  a possible short final packet. After the initial proof, three revisions
  each replace three adjacent lines and repeat the comparison.
* **Adverse** models 96 brush edits on striped artwork. Each replaces a
  line and requests a crop extending one to five lines on either side,
  clipped to the page. The image has roughly eight dark stripes per line.
  The two encodings therefore have similar costs.

Both use 176 to 208 scanlines. The original routing workload slides a
window along two production lines. Here neighboring packet requests are
usually disjoint and later passes revisit the same data with different
boundaries. Short scattered crops give an index little work to reuse.

## Specialist

A boundary qualifies if one intermediate mode is optimal for every pair
of endpoints of its two adjacent scanlines. Ties count. Compare the cost
of taking each intermediate mode for those four paths. Store qualifying
boundaries in a bit set. Any interval containing both lines can use that
same mode at the boundary, so its minimum cost separates into a cost for
the entry mode plus a cost for the exit mode.

For clarity, let F(i) be the two minimum costs to reach boundary i from
either initial mode. Let B(i) be the two costs to finish from i with
either final mode allowed. Let G be the minimum cost of the whole page.
For a query from l to r containing a qualifying boundary, the answer for
entry s and exit t is

```text
B(l)[s] + F(r)[t] - G
```

Both partial paths can go through the same intermediate mode. The first
term includes the desired path from l to that boundary plus the cheapest
suffix from there to the end. The second includes the cheapest prefix to
the boundary plus the desired path from there to r. The extra prefix and
suffix form an optimal whole-page path costing G. If the boundary test
fails, the specialist directly multiplies the interval's matrices in order.
A longer interval may still separate without a qualifying adjacent pair.

The implementation builds the forward and backward costs lazily. It
stores the difference between mode costs at each boundary and prefix
increments for the forward literal cost. After a correction, only the
two neighboring boundary tests can change. Repair each sequence of cost
differences until it stabilizes. A changed absolute increment invalidates
the prefix sums, which are rebuilt on the next qualifying query. No
future event is inspected.

Storage is linear in the number of lines. Repair and prefix rebuilding
can each touch the entire page. Bit operations also depend on the number
of machine words in the boundary set. In the striped case no adjacent
pair qualifies, so the specialist pays for the tests and scans the crops.

Run `python3 -B check.py PATH_TO_TRIAL_PY` on Python 3.10 or later. The
check compares complete ordered replies on seeds 1 and 2 and enumerates
mode paths for small cases with ties, repeated edits and empty ranges.
