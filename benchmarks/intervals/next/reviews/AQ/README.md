# Editable production queue audit

Each job consumes its assigned work units plus a slot-dependent handling
cost. An interval returns the final machine phase, job count, total work
and sum of completion times measured from the start of that interval.
Repeated jobs retain their original slot. Appending a segment delays each
of its jobs by all preceding work, so joining segments in reverse order can
change the answer.

The oracle weights each job's work by the number of completions it affects.
For long repeats it sums the weights of each phase using arithmetic
progressions. This avoids expanding a run of up to 2⁶³−1 jobs. Items and
contributions cannot be hashed, compared or truth-tested. The audit checks
both engines against the oracle, including exact types, mutator returns and
saved answers after engine disposal.

## Cases

- The ordinary queue has 29 slots. Three startup phases lead into a cycle
  of five. A cleanout in the first block changes the incoming phase of
  untouched later blocks. Repeat requests enter a known cycle away from
  its starting phase, stop partway through that approach and cross groups
  of 64 turns. Repeated edits to one slot test last-write order.
- The adverse queue has 139 slots and one phase. Sixteen ranges vary the
  partial edges around the same fourteen complete blocks. Changes at both
  ends, next to the midpoint and inside the clipped last block test which
  cached summaries remain valid. A dense replacement precedes a sparse
  one. Requests at 129 positions then exercise cache turnover, promotion
  and edits affecting both old and newly promoted entries.

| Calls per engine | Queries | Repeats | Replacements | Clears |
|---|---|---|---|---|
| Ordinary | 39 | 82 | 19 | 3 |
| Adverse | 205 | 134 | 6 | 1 |

Both engines matched all 489 calls each. All 920 retained query and repeat
answers also matched on reinspection.

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` on
the inspected modules. The script identifies the engine, stream and call
on a mismatch and exits unsuccessfully. It tests valid sequential inputs.
The examples do not exhaust phase graphs or block widths. With frequent
edits near a midpoint, a long series of cached partial results may have
to be discarded even after a single replacement.
