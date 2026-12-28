# Counted transition workloads

`analysis.describe(((nexts, costs), requests))` returns a fresh dictionary of
integer totals for one batch. Each table has `states` rows and `symbols` columns.
A request `(start, runs)` resets the state to `start`. Each tuple `(symbol, count)`
in `runs` applies the transition from the current state that many times. Costs
affect the accumulated answer only, so their values do not enter these statistics.

```python
from analysis import describe

spec = (((1, 0), (0, 1)), ((-2, 0), (3, 1)))
requests = [(0, ((0, 2), (1, 0), (0, 3))), (1, ((0, 5),))]
d = describe((spec, requests))
assert d["steps"] == 10 and d["effective_runs"] == 2
assert d["shared_prefix_steps"] == 5 and d["within_run_revisits"] == 4
```

## Reading the counts

- `table_cells` counts state-symbol pairs, each holding a target and a cost.
  `requests` and `runs` count the supplied records. `empty_requests` counts empty
  tuples of runs. `zero_step_requests` also includes all-zero tuples.
- `zero_runs`, `unit_runs` and `runs_over_states` count raw lengths equal to zero,
  equal to one and greater than the state count, respectively. `max_count` is
  the largest raw count. `count_bits` sums their binary bit lengths, zero contributing
  no bits. `steps` sums counts and `max_request_steps` takes the largest request sum.
- Dropping zeros and joining neighboring equal symbols within each request gives
  `effective_runs`. `symbol_switches` counts boundaries between those blocks.
  `used_symbols` counts symbols with positive volume. `busiest_symbol_steps` is
  the largest step total for any one symbol.
- `distinct_starts` and `distinct_requests` use the original input, including
  zero runs in request equality. `distinct_positive_runs` counts distinct positive
  (symbol, count) pairs. `distinct_run_inputs` also distinguishes the state on
  entry to each such raw run. `visited_cells` counts different (source state,
  symbol) pairs across all steps. `within_run_revisits` counts steps that reuse
  a cell already visited in the same raw run.

For each adjacent pair of requests, `adjacent_repeats` counts exact matches and
`start_changes` counts different starts. Compare raw runs by position, counting
each unequal pair and each unmatched tail entry once. The four `run_changes_*`
bins (0, 1, 2–3, 4+) partition the pairs by that count. This measure is sensitive
to shifts. Starts are excluded from the bins and from the following stream
comparisons. `equal_stream_pairs` counts identical symbol sequences,
`shared_prefix_steps` sums their common prefix lengths across all pairs, and
`shorter_stream_steps` sums the shorter lengths as a denominator. All maxima
default to zero. No comparison crosses a batch boundary.

## Method and checks

A fixed symbol determines one successor per state. At the first repeated state
the path cycles, so the remaining step count modulo the cycle length gives the
exit offset. Prefix comparisons consume matching merged blocks up to the first
symbol or length mismatch. No expanded stream is stored.

For Q requests, R raw runs, S states and M symbols, expected time with ordinary
hashing is O(M + Q + R + Σ min(count, S)). Extra space is O(M + Q + R + S·M)
for the live batch, with no retained data between calls. Valid tuple inputs are
assumed. These are workload counts and do not estimate elapsed time.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
