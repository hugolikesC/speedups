# Auditing repeated routing and edited ranges

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
Python 3.10 or later. Inspect both input modules before use. The check
imports them as executable Python and exits nonzero on a mismatch.

A print finisher advances between bins. A command may route a sheet or
move silently. The report records the sheet count, the number of drops
in bin number between consecutive printed sheets, and the first and last
four marks. Each mark includes the bin, absolute instruction offset,
command code and a boolean routing flag. Silent sequences contribute
`None`. Joining reports in the wrong order can change the boundary count
and the retained marks.

For ordinary requests the oracle follows the commands literally, collects
all marks and then computes the report. Repeating a command keeps its
offset fixed. The mixed workload edits an 83-command plan, including
duplicate writes and changes to a clipped final block. Distinct starts
can reach the same bin at a block boundary. A separate single-bin case
changes a boolean code to an equal-valued integer and checks exact types.

The adverse route has a 13-bin cycle. Two feeder paths merge before
reaching a nonzero phase. A third enters elsewhere. Requests end just
before, at and after entry and wraparound. Later replacements mute whole
feeders and parts of the cycle. The workload also revisits a position
after using 80 other positions. For 17 very large repetitions up to
2⁶³−1, the oracle uses the specified route directly. It counts the drops
over complete laps and remaining edges and calculates the boundary marks
by position. It discovers no cycles from the evaluator.

| Case | Queries | Repeats | Edit batches | Clears |
|---|---:|---:|---:|---:|
| Ordinary | 126 | 35 | 18 | 4 |
| Adverse | 7 | 284 | 2 | 1 |
| Single bin | 8 | 3 | 2 | 1 |
| Empty plan | 1 | 0 | 1 | 1 |

Both implementations matched the oracle on these 494 calls each.
All 464 replies per implementation were checked again after dropping
the engines. Opaque commands and reports reject comparison and hashing.

The tests cover these traces, with no guarantee for all transition graphs.
In particular, distinct requests ending inside a long rotated lap may
still require a linear fold even after the cycle has been found. The
compact report also does not exercise unbounded contribution growth.
