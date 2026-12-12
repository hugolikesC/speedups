# When the seventeenth ID changes everything

In a sequence of 4,112 requests cycling through 17 IDs, a least recently
used cache with 16 entries misses on every request. At 17 it misses just
17 times. This is an intentionally difficult [example for grouping](../Q/README.md).
Changing the number of distinct IDs or the cost per lookup changes the
conclusion.

[Complete timings](RESULTS.md) · [Group sizes](WIDTH.md) · [Summary](SUMMARY.md)

## What the caller wants

Given one flat list of IDs, return one flat list in the same order. Here
the caller controls when to submit groups. The list already exists when
the clock starts. A service which promises each answer before receiving
the next request cannot make this transformation without changing the
interface. The larger group can increase time to first result.

Table uses a precomputed dictionary. JSON parses a prebuilt document
containing 24 amount records and sums its fields. Each gives exactly the
same integer for the same ID. The ID counts are 16, 17, 33 and 4,112.
The last case has no repeated IDs. Every method starts cold.

- Direct uses a single list over a map. The LRU controls wrap the supplied
  evaluator once, with 16 or 17 entries. Unbounded uses the same decorator
  without eviction.
- Fixed slices groups of up to 64 starting from the beginning. Short first
  puts the incomplete group first, followed by full groups of 64. Both
  use the [package](../../../docs/batched.md) with 16 entries between groups.
- Optimal creates singleton requests, runs the [offline planner](../Q/boundaries.py)
  to choose the cuts that minimize calls and executes those groups. It pays
  all planning costs. The planner is given IDs, sizes and capacity. It has
  no access to the results.
- The [second comparison](WIDTH.md) uses the same package for every group
  size from one to the entire list. The placement of the short group is
  fixed in advance. The three additional controls receive the original flat
  list with no grouping or joining cost.

Timing covers construction, all slicing, evaluation, caching and list
assembly, including the cost of flattening each grouped result. It excludes
fixture creation, answer verification and a separate instrumentation pass.
The scripts check output type, order, length, exact values and preservation
of the key list. Each comparison uses two warmups and [balanced rounds](../../balance.py).
There are 14 measured calls per case in the first experiment and 22 in
the second. Both are demonstrations on constructed data from one machine.

## Reproduce

Run in this directory using Python 3.10 or later. The offline tables
check the supplied trials for CPython 3.10.22, 3.13.18 and 3.15.3. For
the first timing runner, use one of the recorded builds.

~~~sh
python3 -B report.py
python3 -B width.py
PYTHONHASHSEED=280173 python3 -B clock.py > rerun.json
python3 -B clock.py --verify rerun.json
PYTHONHASHSEED=280173 python3 -B width.py --measure > widths.json
~~~

Actual memory depends on answer sizes and the output. In the 17-ID case,
the package can temporarily hold 17 distinct answers despite its 16-entry
boundary. An LRU with 17 permanent slots is the most useful capacity
comparison. The [separate memory test](../O/README.md) uses large results
and a different reference implementation.
