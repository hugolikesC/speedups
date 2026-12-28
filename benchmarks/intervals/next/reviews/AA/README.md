# Auditing an editable print queue

Each job specifies the next machine mode and the work required for each
incoming mode. A tray at position i adds i + 1 units of travel. Repeating
a job keeps that tray position. An answer gives the ending mode, job count,
elapsed work and sum of all completion times. Empty work preserves the
incoming mode and has a contribution of None.

Order matters. Joining two queues adds the left elapsed time to every
completion on the right. The independent check instead weights each job's
duration by the number of jobs still to finish, including itself. It uses
plain records for its own calculations and wraps both items and nonempty
contributions in immutable unhashable values for the evaluators. Those
values reject comparison, truth tests, iteration and direct indexing.

## Cases

- The ordinary queue has 53 jobs and five-item blocks. Overlapping queries
  reach the clipped last block. Repeated edits in one block let the evaluator
  retain both sides. Moving the edit to another block tests whether those
  retained results are retired. Duplicate writes, a broad replacement and
  clearing exercise the same data through different paths.
- The adverse queue has 133 positions and 24 modes. Two transient paths
  join an existing route at different points. The audit also enters a
  separate cycle and a fixed point. For the largest repetitions it uses
  three known approach steps followed by a five-step rotation. The sum of
  the offsets of complete rotations is an arithmetic series. This checks
  counts through 2^63−1 without expanding them. Changing duration at the
  same position tests invalidation even when the route stays identical.

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` on
the reviewed modules. The audit checks every reply against the independent
calculation and checks returned pairs again after releasing both evaluators.

| Case | Queries | Repetitions | Replacements | Clears | Saved pairs across both evaluators |
|---|---:|---:|---:|---:|---:|
| Ordinary | 47 | 26 | 15 | 1 | 146 |
| Adverse | 351 | 343 | 7 | 1 | 1,388 |

Both evaluators agreed with the oracle on these sequences. The large-count
formula covers one specific route. Long paths that end before a cycle may
still require individual steps, and rotating among many incoming modes may
cause repeated index construction. The audit does not bound resource use or
prove correctness for all callbacks.
