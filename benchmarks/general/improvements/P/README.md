# Updating integer reports by inverting the next rank

A report contains independent rows controlled by one integer. On each request
`improved(payload)` returns the complete immutable row vector in input order.
The outer tuple keeps every request, including duplicates. Positions arrive
online and all preparation, caches and saved replies belong to one call.
The inputs and the four operations follow the integer report contract.

## Skip the search after a small change

For each row choose an integer rank that never decreases as the control
increases. Provide a way to find the rank from scratch, and a way to turn
a rank into its answer and the first tick strictly past that rank in the
direction of travel. This inverse must work even for ranks the row skips.

For example, consider departures at seconds 10, 14, 14 and 19. The rank
counts records at or before the cursor. At 9 the next departure is at 10.
A move to 11 crosses 10. Try rank one. Its expiry is 14, so the first
record at 14 is already the answer. No timetable search is needed.
At 14, trying rank two gives another expiry at 14. That guess fails, so
a search skips both tied records and returns the departure at 19.

The proof uses two inequalities. On reaching the old expiry, the rank
has advanced by at least one. If the adjacent rank's expiry is still
ahead or absent, the rank has advanced by at most one. Otherwise locate
the rank directly at the destination. The same argument works going
backward by negating the coordinate and rank. No intermediate ticks need
row evaluations.

* A timetable uses the count above. A tuple prefix at the next integer
  second locates the count without comparing platform identifiers.
* Wrapping uses one minus the line count. With `n = characters - 1` and at least one column,
  rank is `-(n // columns)`. For quotient q above zero, the first
  column count giving a smaller quotient is `n // q + 1`. The reverse
  boundary uses `n // (q + 1)`. Convert columns back to pixels.
* Shipping and sample positions use a clipped floor of `(a*x+b)/d`
  with positive a and d. Rank equals the answer. The next threshold
  for rank r solves `a*x+b >= (r+1)*d`, subject to the upper cap.
  Shipping uses fused rounding. Integer stock can be subtracted before
  rounding up, and each pallet holds a whole number of cartons.

## Keep one pending event per row and direction

The bidirectional endpoint directory and the directional heap sweep
both evaluate changed rows at their destination. Here a directional
sweep uses integer buckets and tests the adjacent rank first. Only
the forward sweep starts immediately. A request below the initial
position starts the reflected sweep from the saved initial ranks.
Each sweep advances its own frontier. An exact cache hit moves neither.

An advance no longer than the number of pending keys probes the crossed
ticks. A longer one inspects the pending keys. Detach all due buckets before scheduling replacements.
Every row occurs in at most one detached bucket. Unchanged answers
share the previous tuple. A changed vector copies all n references.

A jump can leave a gap. For each changed row its old value holds until
its old expiry. A successful guess takes effect at that expiry. After a
failed guess the reverse threshold gives the first tick of the destination
rank. The latest of these arrivals starts the new complete page. Save
earlier buckets and exceptional arrivals for the gap. On a rewind, binary
search the page starts, patch only crossed rows and reuse their destination
values wherever they have arrived. A fresh lookup is needed only when the
requested tick lies between that row’s old and new runs. Earlier pages stay immutable.

Initialization takes n rank lookups and n projections. Each newly started
reverse sweep adds n projections. With ordinary dictionary costs a short
advance of h ticks affecting k rows takes O(h + k) bucket and repair work,
plus searches and output. Long jumps scan at most O(n) calendar storage.
A heap can handle empty long jumps more cheaply, but each heap replacement
can take O(log n) work. Here each skipped rank sequence costs one fresh
lookup and up to two extra projections. A timetable lookup takes logarithmic
work in route length. Rewinds search the history and inspect the gap's
stored buckets. History can retain O(n) indices per changed page on top
of the pages themselves. The cache holds one entry per distinct request.

## Evaluate dense affine ranks together

For affine rows a heuristic chooses buckets when a majority of slopes
are below one quarter. Otherwise, many expiries may coincide. The
competing clipping bands simplify each row to a constant or a quotient.
This specialization packs a whole band into 64-bit fixed-point lanes
using standard wide integer arithmetic and packed binary conversion.

Let Q be 2 to the power 32. Choose an integer origin o and length H
with `H*d <= Q` for every row. For each offset t from 0 through H minus
one use

    A = ceil(a*Q/d)
    B = ceil((a*o+b)*Q/d)
    rank before clipping = (B + A*t) // Q

Upward rounding adds less than t plus one fixed-point units. The next
strictly larger integer is at least Q/d units away, even for negative
numerators. The floor is exact. Large denominators may first be reduced
by dividing a and d by their greatest common divisor g and flooring b/g.
The discarded remainder is below g and cannot change the quotient.

Entirely clipped rows become constants. Signed endpoint checks guarantee
that adding a sign bias where needed keeps every lane within 64 bits.
The packed multiply and add therefore cannot carry into another lane.
Top bits select nonnegative results. Adding the sign bias minus each cap
similarly identifies upper clipping. Unpacking the high 32 bits of every
lane gives the tuple. Each distinct in-band request still processes
linear storage and creates n result slots.

Bands have at most 1,024 positions and rebuild at most once per eight
distinct requests. Fewer than eight rows, short bands, range failures
and uncovered positions during cooldown use exact scalar arithmetic.
A range failure disables packing for the rest of the call. These choices
can lose on a single request, repeated large jumps or mostly clipped rows.
In particular, dense departures with large jumps can pay for a failed
guess and a search on almost every row. Nonmonotone rules require a
different rank or a different method.

## Checks and scope

Run `python3 -B check.py TRIAL_MODULE COMPETITOR_MODULE` with the two
comparison source paths in order. On seeds 1 and 2 the six wrapping,
shipping and timetable jobs have 480 initial rows altogether. Counting
each full pass once per row, the original directory evaluated 1,525
rows and the heap sweep evaluated 796. This implementation made 491
rank lookups including initialization, plus 816 projections. Projections
can themselves require division. These are different operations and the
counts omit calendar maintenance, preparation and output copying.

For the two sample jobs one band per job covered all 76 and 78 distinct
positions respectively. At 80 rows each that is 12,320 output slots,
with at most 320 divisions for the two fixed-point coefficients per row.
These observations give no elapsed performance guarantee. The checks
also compare full types, prefixes and retained answers on ties, clipping,
large integers, reverse gaps and dense changes.

A separate use would be a price preview for multiple suppliers with
sorted quantity breakpoints. The rank is the number of applicable
breakpoints. Even a nonmonotone sequence of displayed prices works if
the underlying rank is monotone and determines the entire displayed row.
