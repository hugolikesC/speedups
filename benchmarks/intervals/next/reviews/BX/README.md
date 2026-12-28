# Checking ordered interval summaries with a production buffer

A production recipe specifies stations in order. Each station adds or removes units from a buffer according to the current feeder mode, then sets the next mode. Every seventh station takes one more unit for inspection. Repeating a station keeps its original position, so the inspection rule applies on every visit to that station.

A reply gives the final mode, visit count, net change, sum of buffer balances after each step starting from zero, and first and last station positions. When two segments are joined, the left net change shifts every balance in the right segment. Reversing them can change the result even when the net change stays the same.

## Independent check

The oracle maintains a separate ordered list of station data. It applies each edit in sequence and computes the balance sum directly. In a run of length n, the change at step j, numbered from zero, contributes to n − j balances. For repetitions above 256 visits, the oracle verifies that the modes after six and twelve steps agree. Determinism then makes each change from step six recur at intervals of six. The oracle sums the arithmetic progression of weights for each such step, including any incomplete last cycle. It uses neither the scanner nor the join function.

Both evaluators receive the same calls. The check compares each reply and its exact field types against the oracle, requires both mutators to return None and checks all saved replies again after releasing the engines. Station and summary objects reject comparison, hashing, truth testing and mutation.

## Coverage

- The ordinary recipe has 57 stations and four modes. Windows grow in both directions, and individual stations are repeated before and after replacement. Periodic clears must preserve edits.
- A 38-station recipe tests a cached parent whose children may be absent. A partial read between sparse edits can rebuild a descendant while the parent remains invalid. Other calls exercise the short last block, duplicate edits, reuse across a disjoint edit, prepends with different incoming modes and turnover of two generations of cached replies.
- The same recipe exercises different routes into two cycles, starts at different points on each cycle and repeats the same station object at two offsets. Counts include 87, 88 and 89 around the route selection threshold and extend to 2⁶³ − 1.
- Further traces put pressure on repetition storage at 131 positions, refine 65 single-station blocks under 35 incoming modes and check empty input.

## Running the check

Review both modules before loading them. Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with Python 3.10 or later. A mismatch raises an error and exits unsuccessfully.

Both implementations matched the oracle on 692 calls each, comprising 404 queries, 250 repetitions, 32 replacement batches and six clears. All 654 saved replies per implementation also matched. These deterministic examples cover a restricted set of transitions for very long runs. They establish no general correctness or performance guarantee. In particular, an edit inside a previously unsplit subtree can still require scanning large unchanged portions on the next read.
