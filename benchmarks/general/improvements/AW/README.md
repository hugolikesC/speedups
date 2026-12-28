# One admission per row for ordered budget queries

A batch asks for the first few rows under each of several budgets. Each
request has a cap and a nonnegative quota. A single positive cost per row
governs every comparison. Results are tuples of zero-based row IDs in
input order, one tuple per request, including repeats.

For example, a venue directory can list rooms in preference order and
offer several limits on estimated walking time. With costs 14, 6, 10, 4
and requests `((10, 2), (15, 2), (8, 1))`, the replies are
`((1, 2), (0, 1), (1,))`. Room 1 belongs to all three replies. Record it
once under 8. After room 1 the budgets 8 and 15 are full. Only budget 10
matters at room 2, and room 3 needs no evaluation.

## Shrinking the range

Group positive caps at their largest positive quota and sort them. For
each row find the lowest qualifying cap in the current range. Append the
ID only to that cap's bin. A row too expensive for the top cap can leave
immediately. All preparation and storage belong to one call.

The count for the top cap equals the sum of bin sizes through that cap.
Each admission increments this count once. When the top fills, subtract
its own bin size to obtain the count for the next cap down. Repeat while
full. At the lower end, keep the sum of the closed low bins. Add the
size of the first open bin to test that cap's quota. Advancing either
end costs at most one step per cap over the scan.

These updates work because qualifying budgets form a suffix. At any
remaining cap, all earlier qualifying IDs have been placed at or below
that cap. Removing a high cap discards only IDs too costly for the next
one. Closing a low cap freezes a sufficient prefix, and future cheaper
rows enter at the new lower end. Even if a cap in the middle filled
earlier, later IDs cannot displace its first matches. Every recorded ID
appears in the then highest cap's answer, since that cap was still open.
Consequently the number of admissions equals the number of distinct
returned IDs in the job.

## Rebuilding prefixes

Visit caps in ascending order. Each bin adds an ordered run of IDs.
Merge by sorting the two runs together, keep at most the largest quota K
and snapshot the result as a tuple. A discarded ID already has K earlier
IDs ahead of it at every larger cap. Empty bins can reuse the snapshot.
Slice to each cap's quota, then to each request's quota in original order.

Highly unequal quotas can make repeated copying expensive. With t IDs
in bins so far, a changed snapshot retains min(t, K) IDs. Sum the number
beyond the local quota over the nonempty bins. If this sum exceeds the
number of admissions, switch to linked lists before building any snapshots.

In this case a heap merge reads the bins in ID order. A monotone stack
finds the nearest earlier ID of equal or smaller bin rank. A popped ID
can never be that predecessor again, since a closer ID with a smaller
rank now exists. When inserting in increasing rank and then ID order,
exactly those earlier IDs of equal or smaller rank are already present
to the left. Splice after the recorded predecessor and walk only the
requested prefix. For 128 rows with costs descending from 128 to 1,
quotas of one at caps 1 through 127 and 128 at cap 128, this avoids
building snapshots with 8,256 entries in total. The linked version
inserts 128 nodes and reads 255 answer entries, plus the merge and stack.

## Deciding a row

The common mechanism needs a classifier that returns the first feasible
budget still in range. The following shortcuts depend on the cost model.

* **Unlimited packs.** Choose a best unit price p/s by cross multiplication.
  Fractional cost rounded up and a whole purchase of that size bracket the
  cost. If needed, search reachable remainders only up to the last budget
  below the whole purchase and within the active range. A result one above
  this cutoff suffices if the search fails. At a given remainder a cheaper
  partial purchase admits every continuation of a dearer one. An offer of
  u units for c adds a nonnegative excess of cs − up over the fractional
  cost in scaled units. Skip it if this alone exceeds the available excess.
* **Positive rectangular grids.** Charge both endpoints, one per interior
  cell and the unavoidable extra costs on the first and last interior
  diagonals, counting a shared diagonal once. A right or down walk choosing
  the cheaper neighbor is a feasible witness. If it fits the first possible
  cap, that rank is settled in O(height + width) work. A failed witness
  triggers the rolling minimum path recurrence over the grid. Greedy
  choices alone can lead into an expensive corner.
* **Greedy word wrapping.** Width w is at least 12. Words contain 1 to 12
  printable nonspace ASCII characters with single spaces between words.
  Each nonfinal line consumes between w − 11 and w + 1 characters including
  its separator. With n characters and c lines left, n at most
  w + (c − 1)(w − 11) guarantees a fit. At n at least c(w + 1) it is
  impossible. Update both margins at each greedy break. A failure advances
  to the next cap without restarting. One break loses at most 12 slots, so
  one extra line restores positive room. A guaranteed fit ends the scan.

The pack search has a further bound. Some optimum contains fewer than s
packs of other types. Otherwise the s + 1 partial sums of the sizes of s
such packs, starting at zero, repeat a residue modulo s. Replace that
nonempty block with base packs of exactly the same total size at no
greater cost. Repeat until fewer than s remain. For demand N and maximum
size M we can therefore prepay the positive part of
ceil((N − (s − 1)M) / s) base packs. For sizes and prices (7, 7), (5, 6)
and (4, 5), demand 1,000 leaves just 41 units after prepaying 137 packs.
With a fixed menu the residual state space is bounded independently of N.
Large sizes can still give a large pseudopolynomial search, and arithmetic
on large integers has its own cost.

## Comparison and limits

The cumulative membership masks in `strong` also group by first qualifying
cap. The shrinking range avoids storing wide masks and can end discovery
early. The descending successor scan in `optimized` and the competing
cutoff search both remove filled interior caps promptly. The latter also
uses reachable remainders, endpoint and diagonal bounds, and a final-line
allowance. Its dense text path scores once and filters with `compress`.

On the eight original jobs from seeds 1 and 2, the sum of reply lengths
at the maximum quota for each cap is 594. The sum of distinct ID counts
per job is 168. These are 594 membership appends in the descending scan
and 168 admissions here. Excluding the two dense text jobs, the competing
cutoff search also makes one append per membership, 255 against 72
admissions. The dense filtering path uses different operations. These
counts exclude classification, assembly and output. For 128 distinct
budgets all accepting the first 64 pack rows at quota 64, both scans
append 8,192 memberships. The bins use 64 admissions and one nonempty
snapshot. There are still 8,192 logical answer entries.

For Q requests, D active caps, R visited rows, B admissions and Z returned
entries, grouping and rank searches use expected
O(Q + (D + R) log(D + 1)) work apart from scoring. With linear merging of
two runs as in CPython's adaptive sort, the snapshot rule bounds assembly
by O(D + B + Z). The linked alternative costs O(D + B log(D + 1) + Z).
Storage including replies is O(Q + D + B + Z) plus scoring scratch.
These estimates assume ordinary dictionary costs and fixed-size arithmetic.

A buried cap can cause extra scoring. Request `((1, 1), (10, 1), (100, 96))`
and start with an exact ten-unit pack priced at ten for demand ten. Follow
with 95 rows of demand ten offering (3, 3) and (7, 7). Cap 1 stays open,
so the filled middle cap still triggers 95 mixed searches here. Both
scans can drop it immediately. Short text can also favor direct filtering,
and an unsuccessful path witness adds work before the full grid search.

Run `python3 -B check.py trial.py competitor.py` with the two source
arguments supplied in that order. The check compares complete values and
types against direct scoring, including reversed inputs, boundary cases,
unequal quotas, repeated offers and the buried cap example.
