# Fixed reverse index

`candidate.run(evaluate, initial, frames)` yields a fresh ordered list for
every frame. Use a stable initial dictionary, complete deltas and deterministic
evaluations that depend only on the request ID and `read(key)`. A delta value
of `None` deletes a key. Missing reads return `None` and create dependencies.

Each touched key stores its value and a list of subscribers together. One
calculation shares a single token across all its reads. A repeated read sees
the same token at the end of the list. Changing any observed value empties
the token, invalidating the answer and disabling its other subscriptions.
Only a new request can rebuild it. If all observed values stay equal, the
same sequence of reads and decisions follows, including conditional branches.

Every miss records dependencies. Repeated request lists reuse a private
result vector. Sparse edits can patch unique positions. Other refreshes use
`operator.itemgetter` for bulk lookup, preserving duplicate IDs. Producing
the output list still takes linear time. Periodic sweeps reclaim obsolete
links. Many distinct live requests or keys can keep growing memory use.

## Checks and development measurements

Run `python3 -B check.py` with Python 3.10 or later. A forward scan of stored
read values independently checks which IDs should run. The public
`check.audit` and `D/probe.audit` also passed on CPython 3.13 and 3.15.

The twelve public synthetic streams informed development. On CPython 3.15.0,
both seeds together gave the following results. A win means a lower median
time for this index. Ratios are geometric means of comparison time divided
by this index's time.

| Comparison | Wins out of 24 | Ratio | Sum of median times |
|---|---:|---:|---:|
| Direct | 10 | 1.309× | 56.15 ms |
| Original indexed | 24 | 1.432× | 75.96 ms |
| Adaptive E | 11 | 0.874× | 42.16 ms |
| Fixed reverse index | | 1.000× | 51.09 ms |

Both fixed indexes made 37,207 evaluations and 195,911 reads. Heavy churn
can favor direct work. On `g-signs` with seed 771217 this index took 3.08 ms
against 1.59 ms direct. Adaptive E also had the lowest total here.

To repeat this comparison, use `PYTHONHASHSEED=280173` and the public
`benchmarks/changes/measure.py` function `one`. Supply direct, indexed, E and
this implementation in that order. For each seed, 399989 then 771217, use
one `Random(seed)` for the streams in `FGHJOP` order. Each timing includes
initialization, edits, tracking and output. These development measurements
use eight timed rounds per stream and exclude the source history.
