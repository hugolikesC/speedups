# When change schedules miss reuse

**Verdict — a useful niche optimization.** Grouping argument schedules
worked well on synchronized controls. A new departure-board example gave
the same 9,216 application calls for batching, ordinary change propagation
and per-stage memoization. Sharing work across uses of the same function
reduced the body evaluations to 2,661. A specialized loop reached 2,661
with far fewer lookups. These counts support conditional savings only.
No elapsed time was measured.

## Run the comparison

Use Python 3.10 or later. The optional directory should contain the
reviewed change-schedule implementation in `experiment.py`.

```sh
python3 -B independent.py
python3 -B independent.py DIRECTORY
python3 -B independent.py DIRECTORY --detail
```

The first command runs the independent algorithms alone. Each method must
produce exactly the fresh evaluator's complete ordered list of tuples.
The checks keep the answers through a second, reversed queue and verify
that the original patches and saved replies remain intact. They also
exercise 64 short queues, empty outputs, zero-input stages, repeated and
permuted parents, simultaneous changes and unhashable callable objects
that compare equal despite doing different work.

## Independent controls

`runs` keeps timestamped changes for each column. At each stage a cursor per
argument advances to the next change time. It applies all changes there
before calling the function. Equal consecutive results collapse. This
retains one time/value pair per actual change including initialization.
For arity k and u distinct event times it checks k × u cursors. The same
merge on observed columns restores every requested output, including
duplicates. `runs+local` adds an exact memo table discarded after each stage.

| Synthetic case | Requests | Fresh calls | Dirty | Runs | Runs + local | Batch | Batch + pool |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Departures | 96 | 9,216 | 9,216 | 9,216 | 9,216 | 9,216 | 2,661 |
| Paired meters | 145 | 6,960 | 336 | 336 | 336 | 336 | 336 |
| Status indicators | 128 | 6,144 | 6,144 | 6,144 | 192 | 192 | 192 |

## A reusable improvement

A stage's first occurrence of an argument tuple can already be familiar
to another stage. `pooled` groups sites by the **same live callable object**,
arity and the positions and values of untouched direct source arguments.
It adds a queue-local dictionary only to repeated groups. Exact argument
tuples are still checked in their original order. The constant test avoids
sharing across unrelated settings. It can also miss overlap if one site
reads a constant and another sometimes produces that value dynamically.

The graph keeps all callables alive, so their identities remain distinct.
The rule requires a fixed pure function for which equal arguments are
interchangeable across all grouped sites. It inherits the original
immutable-value restrictions. Never merge two functions merely because
their names, code or equality tests agree. Only previously computed
results of the same function with equal arguments can be substituted.
Induction over the graph therefore preserves every observation.

### Why the departure board changes the count

At each of T consecutive minutes, n panels evaluate walking delays from
0 to n − 1 minutes, then calculate service options, choose a departure
and display it. Each panel sees a new input every minute. Across panels
there are only T + n − 1 readiness minutes. The chosen departure and
waiting time determine the readiness minute. Hence the pooled work is
`n × T + 3 × (T + n − 1)` bodies against `4 × n × T` per-stage calls.

With 24 panels the original batch gathers 13,824 argument fields, builds
4,608 joint-key cells and emits 2,496 fields. The adapter retains those
costs. It reads 96 patches again, examines 144 edges and builds 96 site
signatures with 24 fixed pairs. Three pools do 6,912 exact tuple probes,
6,555 hits and 357 insertions totaling 833 top-level key and result cells.
Omitting the constant filter gives 9,216 probes and 7,745 cells. The filter
saves the entire useless cache for adding different walking delays.

There are still 9,216 dispatches. In the adapter, 6,912 wrapper calls plus
2,661 body calls amount to **9,573 Python invocations** at that boundary.
A win requires the work inside the avoided bodies to exceed wrapper,
discovery, hashing, comparison and retention costs. Nested tuples also
cost more to hash than their top-level field counts suggest. The caches
grow with distinct arguments until the queue ends.

If only the panel labels are needed downstream, the hand-written `fused`
control caches the final label by readiness minute. It calls the same
bodies 2,661 times using 2,304 integer lookups, 119 writes, 238 retained
key and result cells and 5,084 argument reads. Prefer this simpler control
when the application exposes that boundary.

## Where each approach loses

- **Paired meters.** Each update increments one of 48 counters. All 24
  meter pairs occupy disjoint total ranges. Dirty propagation visits 336
  stages after indexing 72 edges. Runs keeps 528 time/value pairs and
  checks 3,984 cursors, including output. Batch uses 6,960 joint-key
  cells and stores 10,440 code positions. Pooling adds 336 fruitless
  lookups and 840 cells. Automatic fallback reads 288 patch items across
  two passes instead of 144.
- **Status indicators.** Two common switches and a unique request number
  drive 24 sites. Here the original batch is persuasive. It gathers 384
  argument fields against 12,288 for online memoization, both with 192
  calls. Shared alignment reduces joint-key cells from 6,144 to 256 against
  rebuilding. All 3,200 output fields are preserved. The extra pool gets
  zero hits because the actual site codes occupy disjoint ranges.

The tests found no discrepancy in the original answers or its per-stage
call-count claim. That claim leaves room for common-subexpression reuse
across sites. This review uses conventional change streams, memoization
and constant specialization. It makes no novelty claim.
