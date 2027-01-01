# Checking ordered stock balances across edits and repeated actions

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
reviewed source files. Each trace runs in order against both evaluators
and a separate stock ledger. A disagreement or exception stops the run
with a nonzero exit code. The trace name, request number and evaluator
identify the call to replay.

A line controller visits stations that transfer stock into or out of a
buffer. Each visit takes one tick. Transfer depends on the current phase
and the station's absolute position. A repeat keeps that position fixed.
Starting from zero, report the outgoing phase, elapsed ticks, net stock,
sum of end-of-tick balances, lowest balance including the start and the
first tick at that low. Negative balances represent unmet demand.

The join shifts the right balances by the left net and its times by the
left duration. Earlier minima win ties. This describes concatenation, so
grouping is free but order matters. Station and balance objects are frozen,
unhashable and reject comparison. The audit checks plain tuple and integer
types, the empty identity, mutator replies and every saved answer again
at the end of its trace.

## Independent ledger

The oracle records actual running balances without calling scan or join.
After S visits to one station with S possible phases the controller is on
a cycle. The next S visits include a return to that phase. For long runs,
each subsequent lap shifts the sampled balances by the same net change.
Their sums form an arithmetic progression. The earliest minimum across
complete laps occurs in the first lap for nonnegative drift and the last
for negative drift. The ledger also checks the initial and final partial
segments separately.

## Observations

| Trace | Queries | Repeats | Replacements | Clears | Saved replies across both evaluators |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 121 | 112 | 29 | 7 | 466 |
| Adversarial | 592 | 1,120 | 6 | 2 | 3,424 |

Both evaluators agreed with the ledger on all 1,989 requests per evaluator.
The ordinary schedule uses 79 stations, nine phases and a local random
generator seeded with 1. It interleaves partial and full queries with
repeated visits, duplicate edits and clears.

The adversarial schedule uses 187 stations and 23 phases. One path joins
an existing route before its cycle, another joins inside the cycle.
Requests stop on both sides of the shared anchor. The schedule changes
drift, replaces a station during an unfinished walk and tests counts
through 2⁶³−1. Visiting every phase at 179 positions exposes 4,117 distinct
transitions. A further 513 distinct overlapping queries exercise reply
eviction.

These are bounded examples. The balances can coincide for different
histories. Agreement does not establish correctness for all associative
joins. Alternating short walks from different phases can displace the
one unfinished walk per position, requiring the same joins again. No
elapsed time or cache hit rate was measured.
