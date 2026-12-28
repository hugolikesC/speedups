# Transfer test on calendar conflicts

**This is a niche optimization.** A two-slot cache can skip most searches when
requests cluster in a few free periods. A calendar-specific implementation
needed fewer endpoint comparisons than either traced version in every
family. Four rotating periods defeated all three caches. The evidence
supports conditional reuse and gives no elapsed-time estimate.

## Task and competitors

Use a fixed sorted calendar of disjoint, nonempty half-open bookings. A
request has a recycled ID and integer endpoints 0 ≤ x < y < 2³². Emit
the ID and the first conflicting booking's one-based chronological index,
or zero for no conflict. Preserve order and multiplicity. Start fresh when
the calendar changes. The methods see one request at a time.

* **Binary** uses `bisect_right` on sorted end times. Earlier bookings all
  end by x. Only the first remaining start needs testing against y.
* **Gap** uses the same binary search and saves the free interval between
  predecessor and successor on a zero. Two endpoints certify containment.
* **Boxes** reimplements the original two-rectangle method on that same
  search. It traces both bounds on both axes and joins touching proofs
  with a shared transverse endpoint, retaining their transverse intersection.
  Only zeros are admitted, so the redundant code comparison is omitted.
* **Corner** derives two bounds from comparisons alone. It needs neither
  the search rank nor direct access to calendar entries.

Each cache promotes a hit to the front, evicts the older of two on insertion
and bypasses caching for 32 requests after eight consecutive misses. No
policy uses IDs, generator state or future rows.

## General improvement

`trace_zero(decide, x, y, cost)` requires a pure deterministic decision whose
only input observations are `x < cut` and `y < cut` with integer cuts in
[0, 2³²]. Cuts may depend on fixed data and earlier outcomes. Additionally,
a zero must remain zero for every nonempty subinterval. This applies to
absence of defects, blocked samples or matching events in an interval.

Keep L, the largest failed x cut (initially 0), and U, the smallest true y
cut (initially 2³²). The point (L, U−1) follows the same path. Decreasing x
to L preserves true tests and still fails every failed cut. Increasing y to
U−1 preserves false tests and stays below every true cut. Induction preserves
the next cut. The resulting interval contains the original, hence is valid.
After a zero every valid request satisfying x ≥ L and y < U is covered,
even if its control flow changes. No joins are needed.

Containment is essential. If zero means “contains timestamp 5”, tracing
[1, 10) with the tests x < 6 and y < 6 leaves L = 0 and U = 2³². Reusing
that answer for [7, 8) would be wrong.

## Results and costs

Run `python3 -B independent.py` with CPython 3.10+. Each family combines seeds
17 and 83, two cold starts, 2,048 queries and 32 conflicts. Each stream
recycles 256 IDs. Every 128 rows the generator changes the candidate free
periods. Pair alternates two distant periods. Adjacent starts with the later
of two neighboring periods. Runs selects a period every 16 rows. Rotate
cycles through four distant periods. Endpoints vary within each period.

| Family | Binary comparisons | Gap | Boxes | Corner | Searches, boxes | Searches, corner and gap |
|---|---:|---:|---:|---:|---:|---:|
| Pair | 18,432 | 7,689 | 12,536 | 7,961 | 64 | 64 |
| Adjacent | 18,432 | 7,650 | 14,832 | 7,874 | 80 | 64 |
| Runs | 18,432 | 5,708 | 11,988 | 6,476 | 160 | 160 |
| Rotate | 18,432 | 19,778 | 26,778 | 21,844 | 2,048 | 2,048 |
| Total | 73,728 | 40,825 | 66,134 | 44,155 | 2,352 | 2,336 |

The original join can discard useful coverage. When a later gap is followed
by an earlier adjacent one, intersecting the y spans can retain only the
earlier gap's valid requests. Corner kept both. On this calendar corner
and gap derive identical endpoints. Corner saved 1,204 extra table reads
relative to gap but paid 6,336 wrapped comparisons and 3,330 bound updates.

Each method starts from the same chronological input. Preparing 255 bookings
writes 510 array entries and adds one to each start so a strict upper test
includes equality. No sorting or per-ID index is needed. A perfect tree of
255 ends gives eight endpoint comparisons per search, plus one start test
on these interior queries. Binary performs all 8,192 searches. The table
counts search comparisons, bound tightening, short-circuited guards and
join comparisons, including min/max. Wrapped comparisons are already in
search counts. Reads, allocator work, interpreter dispatch, control and
bookkeeping are separate from the comparison totals.

Corner and gap each used 11,144 probes, 602 writes and 3,904 promotions.
Boxes used 11,142 probes, 618 writes including 17 joins, and 3,889 promotions.
Each traced miss allocates two axis objects. Boxes retains up to eight
bounds, corner and gap four. Per stream,
writes minus joins gives insertions, with evictions after the first two.
A hit pays only when saved lookup work covers discovery, guard and cache
costs. In rotate each cache bypassed 1,632 of 2,048 rows and still lost.
Use ordinary bisection for such streams and prefer the direct gap index
when the application exposes its neighbors.

A separate linear oracle checks every ordered reply before and after more
requests and engine deletion. For each method, a three-booking calendar
also exercises all 8,281 ordered pairs of the 91 positive-length intervals
on endpoints 0 through 13, boundary contacts and additional domain extremes.
Validation is excluded from the work counts.
