# When does looking ahead actually save time?

The [call-count study](../lookahead/README.md) showed that knowing the
rest of the current request list can avoid evaluations at no loss of
ordinary LRU hits. This timing follow-up reuses those public cases and
checks the costs of prediction, eviction and maintaining read dependencies.

[All paired measurements](RESULTS.md) · [Overview](../../../../reports/lookahead.md)

## What changes

- **Direct** always evaluates, with no cache or read tracking.
- **LRU** uses the [same cache implementation](short.py) as One and
  evicts the least recently touched entry on a full miss.
- **One** keeps the oldest entry if it is needed immediately and evicts
  the second oldest instead. At least two slots are necessary. The
  [proof](../window/README.md) covers even adaptive windows.
- **Panel** chooses a victim using all remaining positions in the current
  list. It builds the next-use table only at the first full miss.
- **MRU** evicts the most recently touched entry. It can leave different
  answers for the next list and can lose hits LRU would keep.
- **Tracked** uses the public [TrackedMap](../../../../docs/tracked.md)
  with the same entry count and a link budget of 100 million. The budget
  is a ceiling, with no allocation up front. The runs verify that all LRU
  call and read counts agree.

LRU, One, Panel and MRU inherit the same state checks, edit application,
dependency storage, answer evaluation and reader expiration. They differ
in request handling and eviction. Each retains at most K cached results
and admits each serviceable miss. The link counts, answer sizes and extra
storage needed for the current request list can differ. No method inspects
future frames. See the [complete contract](../../PLAN.md).

## Interpreting the tables

Each suite contains 12 streams run with two seeds. We reused the workload
generators, reference answers and [whole-stream clock](../../measure.py).
The timer starts before cache creation and includes the first evaluation,
all edits, ordered outputs, evictions and final iteration. Generating the
inputs and checking answers are outside the clock. The twelve timed rounds
after two warmups balance position and immediate neighbors. A separate
instrumented pass measures calls and reads.

All results are descriptive. Ratios compare times on these inputs and
include controller overhead. Counts alone say little about an evaluation
that lasts less than a cache insertion. A cache capped in bytes or with
unequal entry sizes would require different rules.

## Reproduce offline

~~~sh
python3 -B benchmarks/changes/retest/clocks/compare.py --check
python3 -B benchmarks/changes/retest/clocks/report.py
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/retest/clocks/compare.py --suite retest --capacity 16 > trial.json
python3 -B benchmarks/changes/retest/clocks/compare.py --verify trial.json
~~~

Switch to `--suite initial`, use capacities 16, 64 and 256, and add
`--repeat` for each second seed. The verification pass compares all three
LRU-compatible variants with a [separate reference](../window/window.py)
on 144 ordered streams, including the recency ordering after each frame.
The offline report checks method and input hashes, frame and output counts,
raw trials, work counters across three interpreters and the randomized
schedule. The [panel checks](../lookahead/check.py) and
[adaptive checks](../window/check.py) exercise additional small traces.
