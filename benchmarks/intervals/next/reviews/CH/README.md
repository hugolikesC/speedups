# Auditing ordered scans after edits

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with trusted copies of both modules. The script compares each implementation
separately with an independent model. A mismatch stops execution with the
workload, operation number and implementation.

## Conveyor log

Three loading strokes lead into a seven-station cycle. A step can deliver a
part, a hold consumes time and a home command returns to the loading phase.
The absolute instruction position contributes to its duration. Each answer
includes elapsed time, deliveries and the sum of completion times. Joining
two blocks shifts all deliveries in the second by the duration of the first.
Reversing blocks can change the result.

The reference lists delivery times for ranges. For repeated steps it sums
an arithmetic progression per delivery station, including the delay before
the first visit. The audit discovers a cycle partway around the wheel,
tests every starting state, crosses exact lap boundaries and goes up to
2⁶³−1 visits. Replacements change the repeated command before and after
the first range query.

## Dispatch queue

Select the earliest ticket of maximum priority, excluding every eleventh
position reserved for express service. An ordinary maximum over eligible
positions provides the reference. The test covers overlapping ranges,
a final block of one item, repeated positions, sparse and dense edits,
and two writes to one position in a batch.

A higher-priority winner can mask an update below it. Removing that winner
must reveal the revised runner-up. A later edit changes the winner's flag
from Boolean false to integer zero, which ordinary equality would miss.

## Results and limits

| Workload | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Conveyor | 84 | 345 | 5 | 1 |
| Dispatch | 772 | 169 | 9 | 2 |

Both implementations matched all 1,387 calls each. The audit also rechecked
2,740 saved replies after releasing the engines. Opaque wrappers forbid
comparison, hashing and truth tests. The cases cover selected valid inputs
and compact contributions. They do not establish behavior for every state
graph. A request ending inside a long cycle before the next lap boundary
can still require a linear sequence of joins.
