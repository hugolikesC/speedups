# Share overlapping range folds without dropping queued replies

Sixteen distinct sliding windows of 512 records need 8,192 record visits by
direct evaluation. One batch visits 542 records, makes 555 joins and
delivers all 16 answers in order. On eight disjoint windows both methods visit
384 records and make 376 joins. The extra work there is eight starts and 28
admission tests. These are operation counts.

## Contract

Each pending request `(rows, lo, hi)` asks for the ordered reduction of
`rows[lo:hi]`, with valid half-open bounds. A queue is finite, indexed,
already available, fixed and drained in full. Sources are immutable, random-access
snapshots. Only references to the **same object** share work. A changed
version must use a new object. Each run uses two pure, total functions,
`lift(record)` and an exactly associative `join(left, right)`. The
summaries are immutable. The caller supplies the answer for an empty
interval, defaulting to `None`.
No neutral element, inverse or commutativity is required.

The consumer sees each reply by value in request order, including repeats.
Callback order, identity, timing and intermediate computations inside a
single reduction must be unobservable. A batch can delay the first reply.
Use direct execution if cancellation, intervening writes, side effects or
strict left association matter. With subtraction on 34 ones, requests
`[0,34)` and `[2,34)` would change the first result from −32 to 30.
Ordinary floating-point addition can also change under regrouping.

## Method and correctness

Take the longest consecutive batch of at most 16 requests on one source
whose common intersection contains at least 32 records. Keep just the maximum
start and minimum end while admitting requests. A short first request goes
straight to the direct fold. A failed probe leaves that request first in
the next batch. Singletons always run directly.

For a shared batch set the pivot to the largest start. Everyone needs that
record. Sort indices by increasing end and extend a fold from the pivot to
each end, recording values in original reply slots. Visit starts in decreasing
order, extending a second fold **by prepending** from just before the pivot.
Join each nonempty left part to its stored right part. The two parts partition
each request in operand order. Associativity gives the direct answer, and
replaying the slots restores queue order.

A batch visits its union once. With constant-size summaries, scratch space
is at most 16 reply slots, one order of at most 16 indices at a time and
constant working values. There is no cross-batch index, prediction, copied
input slice or cache invalidation. The input queue and collected outputs
are common costs. For a variable cap B the two insertion sorts take O(g²)
work per batch of g ≤ B, in addition to O(union length + g) callback and
delivery work under constant-cost operations.

## Two bounds on a bad grouping decision

**Against direct evaluation.** Let D be the sum of the g requested lengths,
U the union length and t the number starting before the pivot. Direct uses
D lifts and D−g joins. Sharing uses U lifts and U−1−[t>0]+t joins. The first
two subtractions account for starting the right and optional left folds.
Every common record avoids g−1 visits, so D−U ≥ 32(g−1). Since t ≤ g−1,
sharing saves at least 62(g−1) callback calls, with neither kind increasing.

The demonstration charges one unit per callback and per planning or storage
operation defined below.
The common g reply emissions cancel. A start includes the first width check.
A candidate costs one identity test, then three bound comparisons on matching
sources, including operand access and bound updates. Each shared batch adds
one setup, endpoint comparisons including prior key access, shifted indices,
9g operations and 2t extra slot accesses. The 9g covers two endpoint loads,
two index insertions, two ordered visits and reply initialization, save and
replay. The 2t covers each extra read and overwrite.

Excluding failed probes, this overhead is bounded by
`2 + 4(g−1) + 2g(g−1) + 9g + 2(g−1) ≤ 58(g−1)` for 2 ≤ g ≤ 16.
Each of two sorts has at most g(g−1)/2 comparisons and as many shifts.
Thus even if the pattern changes on every request, modeled excess over
direct is at most **one unit per singleton plus four per failed probe**.
There is at most one failure at each batch boundary. No old success rate
has to decay before switching.

This unit model omits interpreter and instrumentation costs, allocator
behavior and list capacity changes. For the sliding example, savings require
`7,650 × lift cost + 7,621 × join cost` to exceed the weighted cost of its
491 planning, temporary storage and replay operations. Each callback cost
includes its traversal work. Expensive variable-size summaries, cheap
callbacks or an existing index can reverse the choice. The constants 16
and 32 support the bound above, with no claim of optimal tuning.

**Against hindsight.** Compare lift counts to the cheapest partition into
eligible contiguous batches, charging one visit per union record in each.
Every eligible batch meets at most two greedy batches. Otherwise it contains
the entire middle one plus the next request, contradicting maximality since
eligibility passes to contiguous subranges. Each greedy union is covered
by the comparator unions it meets. Summing gives **at most twice** the
offline minimum, even across abrupt switches. For requests `[0,32)`,
`[0,M)`, `[32,M)` with M ≥ 64, greedy uses 2M−32 visits and the best split
uses M+32. The ratio approaches two. This comparator cannot reorder, share
between batches or relax the admission rules.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` with CPython 3.10+.
Both methods run on identical inputs. The table applies separately to each
of three applications, with every output compared.

| Queue | Replies | Direct lifts / joins | Shared lifts / joins | Extra units |
|---|---:|---:|---:|---:|
| Sliding | 16 | 8,192 / 8,176 | 542 / 555 | 491 |
| Sliding, disjoint, sliding | 32 | 12,672 / 12,640 | 1,452 / 1,462 | 684 |
| Eight repeats, eight independent sources, eight repeats | 24 | 8,576 / 8,552 | 1,408 / 1,398 | 249 |
| Disjoint | 8 | 384 / 376 | 384 / 376 | 36 |
| Alternating snapshots | 16 | 8,192 / 8,176 | 8,192 / 8,176 | 31 |
| Identical length-31 requests | 16 | 496 / 480 | 496 / 480 | 16 |
| Three requests, M = 1,024 | 3 | 2,048 / 2,045 | 2,016 / 2,014 | 31 |
| Intersection 32, both sorts reversed | 16 | 752 / 736 | 62 / 75 | 716 |

The examples compute audio peak and energy, compose job schedules acting
as `t ↦ max(t + duration, earliest_finish)`, and overlay monochrome pixel
masks in painter order. The latter two depend on order. The checks also
simulate each application directly, exhaust 2,401 short queues against a
dynamic program, and exercise empty intervals and batches beyond the cap.
The alternating and length-31 cases miss real reuse. An exact result cache
would help there. For runs of identical requests, even caching just the
last answer can match the shared visit count. The sliding case has no
identical requests.

Related techniques I know include shared database scans, offline range
queries, two-stack aggregate queues and disjoint sparse tables. The specific
combination here builds only requested endpoints around a batch-local pivot
and limits speculative work through a common-intersection test. No novelty
claim is implied.
