# Skip repeated transitions and replay their exact effects

Use this when an input record already says to repeat an action, as in a
queue simulation, flat-color raster run or replay of a held key. Run
`python3 -B experiment.py` and `python3 -B check.py` here on Python 3.10+.

## Contract

`direct(step, state, runs, total=0)` and `jump(...)` both return
`((final_state, final_total, output_bytes), work)`. Each record in the
one-pass input is `(action, nonnegative_count)`. Each pure call
`step(state, action)` returns an immutable next state, a signed integer
increment and a bytes fragment. Equal states must be interchangeable for
every action. Include all feedback in state. Neither the growing total nor
the output can affect the next step. Only their final values are observed.
Inputs must fit available memory, including the materialized reply.

For example, a saturated queue can keep dropping arrivals forever. Keeping
the loss tally separate exposes a repeated queue depth. Moving a clock out
of state when a deadline reads it would be wrong. The deadline case must
emit one alarm at tick 5000 despite 4999 identical empty emissions.

## Discovery and proof

For a run of length n below 64, step directly. Otherwise commit the first
steps as usual while comparing each new state with a checkpoint, for at most
H = floor(n/9) steps. Save the state, total and output length after steps
0, 1, 3, 7, ... replacing the old checkpoint **after** testing for equality.

Suppose the state after i steps equals the checkpoint after j. Then the next
p = i − j actions must reproduce the same transitions, return to that state,
add the same difference of totals and append the same suffix of bytes.
Apply q = floor((n − i)/p) more full periods using this summary. Finish the
remaining fewer than p actions directly. The probe and its output are never
redone, even on rejection. This preserves order, arbitrary fragment lengths
and the state passed to the next record.

**One extra test repairs a truncated search window.** For mark j = W − 1,
where W is a power of two, the window normally ends at 2W − 1. If H cuts
it short, continue ordinary steps to that endpoint and compare once only
when n ≥ 10W − 1. This leaves at least eight more periods of length W.
If the state is periodic by step W − 1 and its period divides W, detection
is guaranteed for n ≥ max(64, 10W − 1). A prior match also suffices.

In the 4096-pixel row, adding 85 modulo 256 has period 256. The mark at
255 first matches at 511, beyond H = 455. One endpoint comparison recovers
14 full periods. This rule can still miss a held key whose 400-tick delay
places its first cycle beyond the last mark.

## Bounds and output guard

* At most floor(n/9) + 1 ≤ floor(n/8) equality tests per eligible run,
  logarithmically many checkpoint assignments, one live checkpoint and no
  cross-run cache. A miss executes exactly n transitions.
* A normal match has p ≤ i ≤ n/9, hence q ≥ 8 and fewer than 2n/9 calls
  if accepted. An endpoint match has i = 2W − 1 and p = W, so at most
  3W − 2 calls, strictly below 30% of n. These are call bounds.
* Silent periods need only arithmetic. For d positive bytes per period,
  make a tile of u = min(floor(4096/d), floor(q/8)) copies. Decline before
  allocation if u is zero or 4 ceil(q/u) > qp. Otherwise append whole tiles
  and one partial view if needed. Tile payload is at most 4096 bytes and
  at most 1/8 of replayed bytes. There is at most one replay write per four
  skipped calls. The 1536-byte frame case would need 256 writes for 512
  skipped calls, so it falls back.

## Cost and evidence

Both paths read R records representing N actions. The jump path pays R
length guards. Grouping raw actions takes N visits and up to N − 1 comparisons,
which can erase any savings. Both paths append B output bytes and copy B
into the final bytes result. The table counts logical payload, excluding
allocator moves and callback internals. Each call also adds one delta and
extends the buffer once, even for empty pieces. Each accepted jump needs
one integer scaling and total update. Large integers or expensive equality
can dominate. With bounded states, arithmetic and constant work per step
plus its output, worst-case work is O(R + N + B). The buffer and final
reply coexist at conversion, so peak storage including output is O(B + 1).
Discovery adds one checkpoint and replay adds at most one tile.

| Case | Direct calls | Jump calls | Tests | Marks | Output bytes | Replayed | Tile bytes | Replay writes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Queue | 7168 | 64 | 64 | 16 | 3 | 0 | 0 | 0 |
| Raster | 12452 | 524 | 520 | 14 | 12452 | 11928 | 1297 | 35 |
| Key replay | 15546 | 1159 | 612 | 20 | 380 | 346 | 42 | 9 |
| Row, no endpoint test | 4096 | 4096 | 455 | 9 | 4096 | 0 | 0 | 0 |
| Same row, endpoint test | 4096 | 512 | 456 | 9 | 4096 | 3584 | 256 | 14 |
| Deadline | 9000 | 9000 | 1001 | 10 | 1 | 0 | 0 | 0 |
| Key warmup | 4300 | 4300 | 478 | 9 | 262 | 0 | 0 | 0 |
| Frames | 513 | 513 | 1 | 1 | 787968 | 0 | 0 | 0 |
| Alternating singletons | 2048 | 2048 | 0 | 0 | 2048 | 0 | 0 | 0 |

Break-even requires saved transition, tally and per-call append work to
exceed the guards, probe loop, comparisons, checkpoint updates, match
arithmetic, tile construction and replay calls. The row trades 3584 calls
for 456 tests, nine marks, one jump, 256 scratch bytes and 14 writes.
There is no elapsed-time claim. This combines established run-length
encoding, Brent's cycle detection, deterministic transducer composition
and buffered output repetition. No novelty claim is intended.
