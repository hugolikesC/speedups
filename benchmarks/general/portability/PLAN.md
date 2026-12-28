# A fixed transfer test for two reuse policies

## Enrollment before measurement

Use the 99 spreadsheet labels A through CU in [the original order](../trial.py).
Odd one-based positions are READ (50 slots). Even positions are FIND (49).
The optimizer for each interface is fixed below. There is no competition
or selection among implementations of that optimizer.

Freeze the common code, this plan and the SHA-256 of every available
`LETTER/workload.py` before timing. Hash application files without
importing them. Record every missing slot. A rejected application needs
a stated reason such as invalid inputs, a wrong specialist or an
unsupported dependency. Never replace missing or rejected applications.
A partial manifest may be superseded by a new, separately named manifest
during intake. Close enrollment before timing, retain the earlier
manifests and use one final manifest for both runtimes. Do not pool
partial and final runs. Report every exclusion.

Use the untimed check to review every included program. An application
error blocks a complete recording until adjudicated. An optimizer error
on a valid job is a failed comparison. Stop and disclose it. Never
exclude an application for exposing a method failure, few hits, adverse
traffic or poor performance. Do not substitute a different algorithm
after seeing these jobs.

## Jobs

Each application supplies `cases(seed)` with ordinary then adverse
traffic. Use seeds **930311** and **149213**, in that order. For each
slot, run both kinds for the first seed and then both for the second.
Each input must vary across seeds. A job is a tuple of rows and a tuple
of requests. Rows are immutable tuples of equal width from 3 through 20.
Fields are plain signed 31-bit integers in [−2³⁰, 2³⁰−1]. No booleans,
subclasses, retained warm state or mutable values. Both traffic kinds
use the same application function and row width.

* **READ** uses 128–768 rows and no requests. A pure `compute(row)`
  may observe only individual fields via valid plain integer indices.
  Each row returns an integer or a tuple of two to six integers.
* **FIND** uses 256–2,048 rows and 12–96 integer requests with at most
  120,000 possible comparisons. A pure `project(row)` returns an integer
  key. Preserve request order and return the first matching position,
  or −1 for absence. Include duplicate projected keys, a missing request
  and at least two different requests.

The output is one complete ordered tuple. Each specialist receives
`special(rows, requests)` and must include all its preparation in this
call. A specialist may know its application's semantics. It cannot use
precomputed answers or a cache shared with earlier calls.

## The four methods

| Label | READ | FIND |
|---|---|---|
| Direct | Map compute over all rows | Scan from the start for each request and stop at its first match |
| Simple | Fresh whole-row functools.cache | Build a dictionary of earliest positions with setdefault, then look up all requests |
| General | [CL Reuse](../ideas/CL/experiment.py) | [CE TwoTouch](../ideas/CE/experiment.py) |
| Special | Application implementation | Application implementation |

Use the original optimizer classes byte-for-byte, with default parameters.
READ Simple can hold every distinct row in the job. Reuse records at most
two access paths of at most eight reads each and shares 64 stored results
across them. A third path displaces the oldest group. At capacity a
new insertion evicts the oldest result from the largest group, favoring
the first group on a size tie. Hits do not refresh insertion order.
Overflow traces are not stored. After 32 consecutive traced misses,
96 rows bypass tracing. Only the computed results are emitted.

FIND Simple and TwoTouch both permit a full index, bounded by the number
of rows. TwoTouch scans on demand and records each successive prefix
position on its second visit. First positions survive duplicate keys.
A completed index can answer misses without another projection.

## Timing and checks

Run regular GIL-enabled CPython 3.13 and 3.15 separately with
`PYTHONHASHSEED=280173`. Run one process at a time. For every job
run one excluded warmup per method and eight scored calls in two
four-round Williams squares. Rotate offsets (0, 1, 3, 2) by each start
index. Order the starts by the digest of the job key, block and start.
Within each square each method appears in each position once and each
ordered adjacent pair occurs once. Store all call times in nanoseconds.

Before every call, replicate each row into a fresh tuple, even where the
source reused equal objects. Copy the request tuple. No row hash is
precomputed on these copies. Collect generation zero before the clock.
Time one complete call, including construction, all output and release
of disposable caches and indexes. The returned tuple remains alive
through the stop. Exclude imports, function binding, data generation,
copying, instrumentation, validation and disposal of the final result.

Compare exact types, tuple structure, order and values outside the clock
using ASCII literals. READ checks direct evaluation and an indexed proxy.
FIND uses an independently constructed reverse-order position map.
Record function-call counts in a separate untimed pass. Count direct
scans through the first match or exhaustion. Simple calls once per
distinct row on READ and once per database row on FIND. Count calls
through a wrapper for General. Counts omit lookup and cache overhead.

## Reporting

Report READ and FIND separately. Within each interface keep ordinary
and adverse traffic and each interpreter separate. For every job take
the median of eight measured costs using the sum of the two middle
integers as twice the median. Best is the lower of Direct and Simple
on that job, favoring Direct on a tie. This comparison has hindsight.
Compare General to Best and to Special. Divide the comparator median
by General's median. Above one favors General. Show the geometric mean
of job ratios, extrema, sums of medians, strict wins, ties, losses and
applications won on both seeds. A timing tie gives neither method a
win. Use unrounded integers for classification.

Include each individual job and its losses. Seeds of one application
share code. This sample of independently authored synthetic applications
cannot establish a universal benefit, a population success probability
or a hardware-independent gain.
