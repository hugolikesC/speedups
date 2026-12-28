# Folding the gaps in an integer schedule

Three jobs need to spread extra actions evenly, keep their order and update a running total. A whole schedule may never repeat during the job. The common shortcut finds a smaller schedule in the gaps between actions and builds the result from repeated byte strings.

Run `python3 -B check.py` with Python 3.10+ and the standard library. The checks use independent application oracles, boundary cases and small exhaustive schedules.

```python
from trial import direct, strong, optimized

job = ("frames", (13, 12, 9, 7, 2, 0, 100))
mask = bytes([1, 2, 0, 2, 1, 2, 0, 2, 1, 2, 0, 2, 1])
expected = mask, (113, 4, 1), 10, 1060
assert direct(job) == strong(job) == optimized(job) == expected
```

Ten of these 13 frames are selected. Their zero-based positions sum to 60, so starting at frame 100 gives 1,060. The mask records every destination, including skipped positions.

## Jobs

Call `cases(seed)` to get four immutable payloads. Each method takes one payload and returns the complete answer. The common builder emits two possible byte strings and sums the zero-based positions of the second choice.

* **Outline** takes a nonempty tuple of integer points. Each edge makes one step per pixel on its longer axis. Round the absolute distance along the shorter axis to the nearest integer, advancing on ties. Emit direction bytes `4 + dx + 3*dy` for unit moves. Return the bytes and twice the signed area, using a straight closing edge for the area only. For a segment of length `n` with `m` diagonal moves at positions summing to `I`, the correction to the straight edge’s cross product is `(2I - (n-1)m)` times the cross product of the axial and diagonal moves. This counts their order in all mixed pairs.
* **Index** takes pairs of nonnegative row counts and positive group counts. For `R` rows in `G` groups, end offset `j` is `floor(jR/G)` for `j = 1…G`. Return each file’s sequence of group lengths as unsigned LEB128 bytes and the sum of the end offsets. With `q, m = divmod(R, G)`, that sum is `qG(G+1)/2 + Gm - I`. The two possible lengths can have different encoded widths.
* **Frames** takes `(length, base, rate, phase, lanes, lane, first)`. A carry selects a frame. Zero skips and values 1 through 255 identify output channels. Use 1–255 lanes. The initial lane is zero-based and advances every tick. Return the mask, next cursor `(frame, phase, lane)`, selection count and sum of absolute selected indices.
* The **adverse** input uses the same outline operation for many small strokes with occasional longer jumps. Dispatch and setup can dominate.

## From individual actions to gaps

Over `T` ticks, add `a` to phase `h` each tick, emit the high token on reaching `b` and subtract `b`, otherwise emit the low token. Require `T ≥ 0`, `0 ≤ a ≤ b`, `b > 0` and `0 ≤ h < b`. All arithmetic is integral.

`direct` does this in one loop. `strong` marks only the rarer event, using the complement `(b-a, b-1-h)` if needed. It builds at most one period of length `b/gcd(a,b)`, accounts for translated copies and emits any partial tail. Both `strong` and `optimized` use the direct loop below 12 ticks.

`optimized` computes `K = floor((h+Ta)/b)` carries. Constant runs use byte repetition. Otherwise the first carry is at `f = floor((b-h-1)/a)`. Write `b = qa + r` and `s = (b-h-1) mod a`. Carry number `j`, starting at zero, occurs at

```
f + j*q + floor((s + j*r)/a).
```

Set aside the leading run through the first carry and the low tokens after the last carry. The remaining `K-1` gaps each contain either `q-1` or `q` low tokens followed by a high token. Their choices follow the smaller schedule with base `a`, increment `r` and phase `s`. If `c` gaps are long and their indices sum to `J`, each long gap moves all subsequent carries one tick later. Hence

```
I = K*f + q*K*(K-1)//2 + (K-1)*c - J.
```

The implementation alternates the sign at each reduction and joins the saved ends in order. It never needs to generate a complete unused period.

## Costs and limits

Euclidean division gives logarithmically many reductions in the base. Each newly constructed long token appears in the final output and contains the corresponding short token. The leading and trailing runs cover disjoint output ranges. Byte work is linear in emitted size, plus the reductions and ordinary application setup. Storage holds the output, temporary tiles and a logarithmic number of fragments. Integer widths also affect cost. Each call starts fresh.

Sparse event marking or a very short period can already be cheap. The shortcut requires a known integer accumulator with fixed choices and fully materialized output that fits in memory. It cannot skip arbitrary callbacks, state-dependent rate changes or observable per-tick effects.
