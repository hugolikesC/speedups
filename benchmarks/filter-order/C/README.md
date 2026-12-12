# Three synthetic alert searches

Run `python3 -B check.py` in this directory using Python 3.10 or later. The
standard library is sufficient. The default integer seed is 451. To generate
a different sample and repeat the checks, run `python3 -B check.py 1291`.

`cases(seed)` in `cases.py` returns a list of three triples. Each contains
a name, a tuple of three predicates in the order described below and a
nonempty list of fresh dictionaries. All data are synthetic. A local
`random.Random(seed)` drives generation. The predicates use no randomness
or stored answers and return exact Booleans for every row in their batch.

Keep a row when all three predicates pass. Preserve input order, object
identity and multiplicity. Each position can use each predicate once at
most. One false result suffices to reject a row. The rows are unhashable.

## What each search selects

| Batch | Rows | Predicate 1 | Predicate 2 | Predicate 3 | Matches at seed 451 |
| --- | ---: | --- | --- | --- | ---: |
| `c-service-feed` | 10,800 | Orders channel | Age at most 600 s | Total stage time at least 750 ms | 759 |
| `c-export-stalls` | 10,800 | Busy or timeout retry | Alert still open | Mean queue depth above its limit | 1,427 |
| `c-shift-handoff` | 36 | Alarm after last acknowledgement | Reference mass below minimum | Three consecutive low readings | 8 |

**Service feed.** The first half contains live traffic. The second mixes
a backlog of order events with fresh arrivals. At seed 451 the share of
events in the `orders.` hierarchy rises from 31% to 83% while the share
inside the time window falls from 94% to 21%. Either cheap test can
exclude a row before the third predicate decodes the JSON payload and
adds up stage durations. Queue incidents affect both the mix and latency.

**Export stalls.** A multiline regular expression searches the log of a
multipart export. Quota and lock warnings also occur. An open status is
cheap to check. The depth test sums six samples and compares the total
with six times the alert limit. Busy periods increase the chance of all
three conditions, so unconditional pass rates tell only part of the story.

**Shift handoff.** Six packing lines contribute six alarms each, shuffled
into one small review list. Some lines show drift, others brief dips or
a scale offset. The last predicate decodes twelve big-endian unsigned
16-bit readings and looks for a sustained dip. With so few rows, even a
small amount of extra setup can outweigh the work saved by filtering.

## Checks and timing

The checker regenerates each batch independently and evaluates every
predicate on the second copy. It checks the six fixed orders against those
results by object identity. It also reverses evaluation order, checks
thresholds, verifies that input values and order survive, and inspects a
short call trace with individual failures, a repeated reference and an
equal but distinct row. It verifies that global random state is unchanged.

The six columns label predicate order from left to right. Each time is
the median of five runs in shuffled order. The timer covers order binding,
short-circuit evaluation and allocation of the result list. Generation
is timed separately. Result checks run after the timer stops.

On one CPython 3.15.0 run with seed 451, generation took 65.31 ms. The
three medians summed to 9.53 ms in the given orders. Choosing the fastest
measured order separately for each batch gave a sum of 5.64 ms and the
slowest gave 15.85 ms. These last two totals describe the measured range
with hindsight. They include no cost for learning an order. Times vary
with hardware and interpreter, particularly for the 36-row batch.
