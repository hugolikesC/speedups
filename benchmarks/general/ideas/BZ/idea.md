# Validate a cached computation from either side

One unrelated write should be cheap even if an old query read a million
cells. Conversely, one changed switch can make today's query read only one
cell, even after a million background writes. Walk the recent writes and the
old reads in alternating order. Stop as soon as either proves the answer
reusable or a value mismatch forces reevaluation.

## Contract

`Reuse(cells, functions)` copies a fixed array of plain integers and takes
fixed queries. Calls to `put(i, value)` and `pull(q)` are serialized, with
in-range nonnegative integer indices. Query `functions[q] (get)` is total,
deterministic and pure. Its only changing inputs come from `get(i)` during
that call. It cannot retain the reader, reenter, inspect identity, observe
execution count or access mutable state by another path. Results are
immutable values with observable content and order. Only the public put
and pull operations can change the store. Direct execution is appropriate
for side effects, clocks, untracked mutation or identity-sensitive results.

A cold evaluation records distinct cells and exact values in first-read
order. Repeated reads preserve that order. Each query holds one such trace,
its result and its last validated epoch. Each put increments a global epoch,
assigns the cell's timestamp and moves it to the newest end of an ordered
map. Repeated writes use one entry. No reader lists are updated.

* Walk newest writes first, stopping at the previous validation epoch.
  For each new key look it up in the trace. Compare the value only on a
  match, allowing changes subsequently restored.
* Before testing each fresh key after the first, check one more old value
  in first-read order. Looking ahead at the timestamp avoids this scan
  entirely when just one distinct key was written.
* Exhausting either side without a mismatch renews the epoch and returns
  the saved value. Any mismatch reruns the query and replaces its trace.

The newest-write list contains every potentially changed cell since the
last validation. Equality on its intersection with the trace proves equality
of all old reads. The other walk proves that directly. Induction on read
events now gives the same arguments to each next read, the same branches
and the same ordered result, even with data-dependent addressing. Renewal
is safe because the recorded values still equal the current ones.

## Bound and failure case

Let k be the number of old distinct reads, d the number of distinct cells
written since validation, and j the 1-based rank of the first differing old
read, or infinity. Put m = min(k, d, j). Each validation does at most

* m trace lookups and at most m current-value comparisons from those hits,
* m old-order comparisons, and
* m + 1 recent timestamp inspections, including lookahead.

Each completed pair advances both walks. The j-th old comparison must fail
if reached. If there is no difference, today's execution reads all k keys.
Otherwise it must reach the first j distinct keys before it can diverge.
Thus m is also bounded by the distinct reads of **today's** direct execution.
These are logical operation bounds. Dictionary costs are expected amortized,
and integer operations depend on bit width.

For a report guarded by a switch, turn the switch off, then import b
unrelated cells. A newest-only walk can take b+1 probes before discovering
the switch. Even capping it at the old trace size can cost b+1 if the old
report read b more cells. The alternating walk takes one lookup, one old
comparison and two timestamps, independent of b. Today's callback reads just
the switch. Dropping the old trace still releases b+1 entries. This cleanup
is amortized against construction, so the probe bound is **not** a latency
bound for the entire pull.

## Costs and when to decline

Setup copies N cells and Q query references and initializes O(Q) slots.
Each put costs one timestamp update and map relocation beyond direct storage.
Each tracked evaluation adds one trace assignment per callback read. Space
is O(N + Q + sum of live trace sizes) plus saved values and answers.
Timestamps need O(log(puts + 2)) bits. Trace releases, including any final
teardown, sum to at most the number of distinct entries ever installed.
Answer construction, retention, reclamation and any downstream copying
depend on the application. There is no write history proportional to time.

Caching pays when the avoided evaluations cover all write maintenance,
validation, recording, release and extra dispatch costs. On cheap, dense or
write-heavy workloads, consider `Direct`. The optional `guard` uses only
observed work. A validation gets a strike if it misses or if it visits at
least k candidates for a nonempty trace. Two consecutive strikes trigger
six direct pulls, including the triggering pull on a miss. It still
maintains the shared write index. It can sacrifice hits on expensive queries
and reacts late when the workload changes.

## Reproduce

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
The demo compares complete result sequences to direct execution. Modes
`old` and `recent` walk just one side. The first three rows model a workbook
invoice, a floor access traversal and a two-layer preview. Each row includes
the initial cold pull. Candidate counts are recent lookups plus old-order
comparisons. They exclude the separate timestamp and value checks.

| Case | Pulls | Puts | Direct reads | Race reads | Old candidates | Race candidates | Race hits |
|---|---:|---:|---:|---:|---:|---:|---:|
| Invoice | 33 | 36 | 8448 | 1280 | 7332 | 32 | 28 |
| Floor traversal | 33 | 36 | 2788 | 422 | 2618 | 32 | 28 |
| Preview | 33 | 516 | 4276 | 650 | 3716 | 32 | 28 |
| Switch off | 2 | 129 | 130 | 130 | 1 | 2 | 0 |
| Dense unrelated imports | 33 | 4096 | 4257 | 129 | 4128 | 8160 | 32 |
| Buried last change | 33 | 4128 | 4257 | 4257 | 4128 | 8224 | 0 |

For example, the invoice avoids 7168 callback reads. It pays for 36 map
updates, 59 timestamps, 32 lookups, four intersection comparisons, 1280
trace assignments and 1024 discarded entries. The 1280 distinct installations
are included in assignments. The demo prints these counters, retained index
and trace sizes, calls, rebuilds and bypasses for every mode. On buried
changes, the guard reduces 8224 candidates to 2056 and 4257 assignments to
1161 while still running all 33 callbacks. On dense unrelated imports it
forgoes 24 of 32 possible hits. Counts do not predict elapsed time.

The checks enumerate 22,140 small data-dependent reads and write batches,
including repeated and restored edits, then exercise interleaved queries,
retained answers and signed boundary values.

This design draws on familiar memoization, dynamic dependency tracing in
incremental calculation, read-set validation and recency lists. The specific
combination tested here is the two stopping rules with first-read order and
one timestamp of lookahead. No novelty claim or literature survey is implied.
