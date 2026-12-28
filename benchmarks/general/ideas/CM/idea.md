# Automatic jumps in deterministic byte loops

The caller supplies a byte string, an initial control value and one ordinary
step function. No run boundaries, period, state table or composition routine
are needed. The experiment looks for a short repeating input, samples the
running control and uses the actual transcript of a return to that control.

## Contract

`step(control, byte) -> (new_control, delta, fragment)` is pure and total.
A byte is an integer in 0..255, delta is a signed Python integer and fragment
is bytes. The result is the final control, sum of deltas from zero and the
concatenation of all fragments in order. Both `direct` and `jump` return this
triple plus diagnostic counts.

Controls are immutable values. Equality must imply interchangeable future
behavior and equal observable results. For example, a step that distinguishes
`False` from `0` must tag them explicitly. Control need not be hashable.
Anything that can affect later steps belongs in control. The running sum is
write-only from the callback's perspective. Effects, mutable aliases, hidden
positions and dependence on the output buffer violate the contract.

## Discovery, proof and fallback

1. At the start of a full 256-byte frame, look for its first 16 bytes
   repeated at a displacement of 1..16. Use the first match as the stride.
   On a miss, walk the frame directly. Walk short final frames directly too.
2. Walk at most 16 strides normally. Save one checkpoint at stride numbers
   0, 1, 3, 7 and 15, replacing the previous one. At every stride end compare
   control with the active checkpoint. If none match, finish the frame and
   walk up to three more frames directly to limit repeated failed searches.
3. When the control returns, let W be the actual input since the checkpoint,
   D the change in sum and F the output suffix. Starting from this control,
   W must again restore an equal control, add D and append F. By induction,
   k exact copies add kD and append F repeated k times. The initial stride
   guess has no role in this proof. Verify copies with byte equality, growing
   tiles by doubling up to 1,024 bytes and halving at a mismatch or short tail.
   Advance only across successful tests. Unmatched bytes remain unconsumed.
4. After a jump, process up to 16 separator bytes directly and always finish
   at least the original frame. This lets a new probe start inside a following
   run. A short useful run can fall in a blind interval.

All learning steps contribute to the result. No speculative callback runs
twice. There is no cross-call cache. A repeated input with a nonrepeating
control can defeat the method. On 16,384 identical bytes, a counter that
emits once at count 1,001 has an arbitrarily misleading quiet prefix. Treating
that counter as an independent sum would lose the event.

## Deterministic evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The direct loop makes one callback per byte. The two paths share the same
inner loop. Each example checks the entire result including all output bytes.
The independent checks also audit callback and emitted-byte counts, all 16
two-state binary transition tables over short repeating words, and mismatches
near tile boundaries.

| Input | Direct calls | Jump calls | Jumps | Output bytes | Replayed bytes | Verification span |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CR/LF normalization | 16,391 | 21 | 2 | 13,318 | 13,299 | 18,414 |
| Switch hysteresis | 16,132 | 122 | 8 | 7 | 0 | 26,748 |
| Next-fit carton filling | 16,385 | 41 | 1 | 2,730 | 2,724 | 16,344 |
| Drifting counter | 16,384 | 16,384 | 0 | 1 | 0 | 0 |
| Period 17 | 16,320 | 16,320 | 0 | 16,320 | 0 | 0 |
| Short prefix, long different run | 16,384 | 15,360 | 64 | 16,384 | 1,024 | 2,944 |
| 64-byte expansion | 8,192 | 1 | 1 | 524,288 | 524,224 | 8,191 |

The first three sums count logical newlines, active ticks and unused capacity
of closed cartons. Their outputs are normalized text, edge events and closed
carton fills respectively. The 17-byte period exceeds the probe range. In the
short-prefix case each probe catches 16 extra copies of one byte and misses
239 copies of a different byte. The expansion still materializes half a MiB.
These are synthetic operation counts. They establish no elapsed-time result.

## Cost accounting

* The printed N and L are input and output lengths. Baseline work is one
  walk, N callbacks, N additions and N output extensions totaling L bytes.
  Both paths also freeze L bytes into the final result. Input generation
  and comparison of completed results are outside both methods.
* In the jump path, `calls` counts ordinary steps across `walks` loop entries.
  Each `probe` slices 16 seed bytes and searches a 31-byte window. Each
  `hit` starts a search. Each `trial` compares one control, and each `save`
  replaces one checkpoint. `cycles` counts returns, even if no copy follows.
* `tests` counts exact prefix checks. `span` totals candidate bytes including
  failed tests, an upper bound on logical bytes compared. Successful tests
  cover exactly N minus calls bytes. `patterns` totals logical bytes built
  for verification, excluding seeds. Each jump also computes one quotient,
  one sum difference, one product and one addition to advance the total.
* Ordinary calls append L minus `replay` bytes. Replay appends the rest in
  `writes` extensions. `scratch` counts cumulative output bytes formed for
  the copied cycle, batch and tail. For example, the dense case needs 64
  replay writes and 16,384 scratch bytes. These counts exclude allocator
  behavior, buffer growth copies and callback internals.
* At most one extra control and one checkpoint are retained. Beyond input
  and result storage, verification uses bounded tiles. Output scratch is
  O(|F| + 8,192) bytes because it copies one whole cycle even when that cycle
  exceeds the batch target. With bounded step, equality and arithmetic costs,
  time is O(N + L). Large controls or integers incur their actual costs.

Break-even requires the avoided per-step work to pay for probes, extra loop
entries, equality checks, pattern construction, byte verification, jump
arithmetic and replay overhead. Both paths must write L bytes. For example,
the carton case avoids 16,344 calls at a cost of one seed search, ten control
comparisons, four checkpoints, 29 prefix checks over 16,344 bytes, 2,280
pattern bytes, 2,726 output scratch bytes and one replay write. Very cheap
callbacks, expensive equality or mostly irregular data favor the direct loop.

## Related techniques

The ingredients are familiar from run-length encoding, deterministic
transducers, Brent's power-of-two cycle detection and doubling searches.
This experiment combines a bounded stride guess with a single observed
return and exact verification on raw input. No novelty claim is made.
