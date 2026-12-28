# Checking interval results across edits and cache eviction

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` on
Python 3.10 or newer with the two reviewed sources. The audit checks both
implementations against a separate calculation after every request. A
failure raises an exception with the stream and operation number.

## Two ordered calculations

A rotary feeder has five positions. Each job takes its dwell time plus
the one-based address of the instruction and the current feeder position.
It then advances the feeder. The answer includes the final position, job
count, elapsed work units and sum of completion times. Combining adjacent
batches delays every job on the right by the duration of the left batch,
so reversing them can change the answer.

The oracle instead weights each job's duration by the number of jobs
from that job through the end. When one instruction repeats, its address
stays fixed. The same starting position recurs every five visits, even
when the advance is zero. Summing the five arithmetic progressions of
weights handles counts through 2^63 − 1 without unfolding the stream.

A document style query returns the last explicit override, or None.
The oracle searches backward. A later override can hide a change beneath
a parent that still returns the identical object. Removing the override
must reveal the changed child. This is tested across odd tree levels,
a clipped last block, multiple pending edits and repeated writes to the
same position.

## Coverage and limits

| Stream | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Feeder | 76 | 96 | 24 | 4 |
| Overrides | 52 | 17 | 35 | 1 |
| Split pressure | 514 | 0 | 1 | 0 |
| Repeat pressure | 0 | 122 | 60 | 0 |

The checked run matched all 1,002 calls per implementation, including
mutator return types. It rechecked 1,754 saved pairs across both engines
after releasing the instances. Opaque items and contributions reject
comparison and hashing. The checks also distinguish zero from no override.

The pressure tests request nested ranges on a 513-item document and
repeatedly change one instruction while another stays fixed. Counting
retired entries toward the repetition budget can evict summaries of
untouched instructions. The audit checks answer preservation without
observing cache residency. It covers these deterministic streams and valid
calls only.
