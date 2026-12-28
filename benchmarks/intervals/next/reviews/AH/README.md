# Checking queue summaries through edits and repeated runs

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with two
trusted source files. Both evaluators receive the same ordered requests.
Each answer is checked against an independent model when returned and
again after the final operations. A discrepancy raises an exception with
the stream, evaluator and operation number.

A production queue contains jobs and vacant slots. A job takes one unit
of setup plus its size, the slot number modulo five and the current
machine phase. The summary records the job count, total work, sum of
completion times and first and last job records. Concatenating queues
delays every job on the right by the work on the left. This makes order
observable. The replay model instead weights each duration by the number
of jobs still to complete, including that job.

Vacant slots emit the identity `None`. Opaque job and summary objects
reject comparison, hashing and truth tests. An automatic unit job
(`True`) and an explicit unit job (`1`) take equal work but retain their
distinct types in endpoint records. Checks include the exact pair and
field types, state, defaults and mutator returns.

* The ordinary queue has one phase and 145 slots in 21 blocks. Ranges
  share partial edges and alternate with whole queues, repeated jobs,
  sparse edits and changes spanning 11 blocks. A duplicated edit can
  restore an empty block while a change in the clipped final block must
  still reach the root.
* The adverse queue has 137 slots and 29 states. Setup states descend
  to phase six, then jobs advance a seven-position head by size plus
  one. A short walk stops during setup. A longer walk completes a lap,
  and another start enters that known path before reaching the lap.
  Requests probe either side of phase six, churn the reply and position
  caches, and change the same slot to a fixed point, a vacancy and
  rotating jobs. Edits also straddle the split at slot 128.

For long repetitions the oracle handles setup individually and groups
remaining visits by step number modulo seven. For each group, completion
weights decrease by seven, so an arithmetic series gives their sum even
at 2⁶³−1 visits. Every rotating run below 512 visits in the stream also
uses direct replay to check the formula.

Both evaluators matched on 156 ordinary and 541 adverse requests each,
including later checks of all 666 saved replies per evaluator. These
two histories leave other state graphs and larger cache resets untested.
Distinct moving endpoints can still require long scans. The check
measures neither execution time nor storage.
