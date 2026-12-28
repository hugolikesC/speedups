# Jump over verified repetitions in a dense byte frame

For a single proposed period, compare the frame with itself shifted by
that period. One native prefix comparison handles the interior. On success,
reduce at most one period, including any partial tail, and account for the
changing state by summing an arithmetic progression. A wrong period only
changes the work done.

## Contract

`jump(data, start, drain, area=True, period=1)` takes immutable plain
`bytes`, integer state and drain, a Boolean mode and a positive integer
period. For each byte b in order, set x to x + b − drain and then charge
the new x. With `area=False`, charge b instead. Return the exact pair
(final x, sum of charges). Empty frames return (start, 0). Feed each final
state into the next frame, retaining each pair in order if needed.

| Application | State after a tick | Frame charge |
| --- | --- | --- |
| Discrete motion | Velocity after a biased acceleration sample, drain 128 | Displacement in unit time steps |
| Stock accounting | Balance after receipts and a fixed shipment, backorders allowed | Signed stock-days |
| Append-only storage | File size after each append, drain 0 | Bytes in full snapshots if one is taken after each append |

Volume mode gives total receipts or bytes appended. The method estimates
snapshot volume only. Emitting the snapshots, observing every tick,
saturating at zero, or rounding a fee at every tick requires other work.
For example, clipping a stock balance at zero changes the result for
bytes [0, 2], drain 1, start 0 from (0, −1) to (1, 1).

## Discovery and exactness

Use period p = 1 for constant actions or one application hint such as
a seven-day cycle. No search for a best period. With n bytes require
at least two periods and n − p ≥ 2. Test the first and last pairs at
distance p. Then compare the suffix slice of a byte view from p + 1
through n − 2 with the original starting at 1. These tests cover
every pair (i, i + p) once. Equality implies by induction that byte i
equals the byte at index (i mod p). A failure runs the built-in baseline on the full
frame. Separate long runs inside a mixed frame can be missed.

Let n = qp + r. Starting at zero, fold the first r bytes to get (t, U).
Continue through the rest of the period to get its total change D and
whole-period charge A, including U. This split avoids scanning the tail
again. In area mode a period starting at y costs A + py. The q starts
are x, x + D, …, x + (q − 1)D, and the tail starts at x + qD. Thus

```
end    = x + qD + t
charge = qA + U + nx + D [p q(q − 1)/2 + qr]
```

In volume mode only qA + U remains. For p = 1 the first sampled byte
already gives D, so no reducer is needed. The baseline uses `sum(data)`
for the endpoint and `sum(accumulate(data))` for the area, with the
initial state and linear drain corrected outside the loops.

## Work and crossover

Each call has a length guard. The default requires 128 potentially skipped
bytes in area mode, a conservative policy parameter with no timing
calibration. Volume mode defaults to the direct sum. An explicit
`min_skip` can override either choice. No cross-call cache or index.
A probe uses one or two Python pair checks. If both pass, one base
view, one slice view and one `startswith` call cover the interior.
A successful p > 1 uses one additional view and direct fold, or two
of each for r > 0, one divmod and constant integer arithmetic. Failure
uses one full direct fold. No byte payload is copied by slicing.
The guard still takes O(n) worst-case work. There are O(1) extra
objects and integer arithmetic costs depend on bit lengths.

Count one item per reducer input. Area costs 3n items, one pass each
through sum, accumulate and the outer sum. Volume costs n. Count two
byte operands per pair offered to the proof, including sampled pairs.
Offered lengths bound logical work on an early mismatch. These are
algorithmic counts, independent of native vector width and elapsed time.

| Frame | n / p | Direct items | Jump items | Proof pairs | Views |
| --- | ---: | ---: | ---: | ---: | ---: |
| Motion | 8192 / 1 | 24576 | 0 | 8191 | 2 |
| Stock with tail | 7171 / 7 | 21513 | 21 | 7164 | 4 |
| Snapshots | 4096 / 4 | 12288 | 12 | 4092 | 3 |
| Short stock | 28 / 7 | 84 | 84 | 0 | 0 |
| Wrong hint | 7171 / 1 | 21513 | 21513 | 1 | 0 |
| Late defect | 7171 / 7 | 21513 | 21513 | 7164 | 2 |
| Two copies | 512 / 256 | 1536 | 768 | 256 | 3 |
| Volume default | 7171 / 7 | 7171 | 7171 | 0 | 0 |
| Volume forced | 7171 / 7 | 7171 | 7 | 7164 | 4 |

For p > 1 a hit saves 3(n − p) area items and offers 2(n − p)
comparison operands. A last-interior-pair miss pays those operands
on top of the baseline. With equal weight per logical operand, area
breaks even at **two hits in three** on this mix before fixed costs.
For varying lengths, weight each frame by n − p. Early edge rejection
reduces the miss penalty. With fixed overhead priced at H operands, a
single successful area jump needs n > p + H in the same model.
For 0, 1, 2 and 3 stock hits out of three, the candidate offers
107523, 86031, 64539 and 43047 operands versus 64539 direct. A
forced volume hit costs 14335 against 7171, so the cheap built-in
has no favorable length in this model for p > 1.

For machine-specific costs let L price one direct byte, V one reduced
view byte, C one native pair and F the remaining incremental work
(including Python dispatch, edge-check premiums, views and arithmetic).
On a hit with p > 1 the condition is
`(n − p)(L − C) > F + p(V − L)`. If L ≤ C and V ≥ L, increasing
length cannot repay a positive F. With late misses and hit fraction h
the condition becomes `h(nL − pV) > (n − p)C + average F`.
Native comparisons can be cheaper than Python integer reductions.
No wall-clock crossover is established here.

## Replay and background

Run `python3 -B experiment.py` and `python3 -B check.py`. The first
compares full pairs with both built-in and scalar implementations.
The second checks short binary inputs, thresholds, partial periods,
large integers and ordered multi-frame replies with controlled misses.

The design combines familiar periodic-word tests, run-length processing,
prefix scans, affine block composition and guarded fallback. The practical
choice here is to verify a dense frame with one shifted view and split
the representative period at the remainder. No novelty claim.
