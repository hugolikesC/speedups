# Replaying periodic actions in byte streams

Each job is a tuple `(operation, initial_state, data)` with raw bytes. The
answer is `(final_state, total, output_bytes)`. Splitting a job requires
passing the exact state forward, adding totals and concatenating output
in order. Only the state and input may affect future transitions.

| Operation | State | Total | Ordered output |
|---|---|---|---|
| `frames` | Bytes in the open frame, 0–255 | Space wasted in sealed frames | Each sealed frame's occupancy |
| `export` | Inside quotes, 0 or 1 | Commas converted | Original bytes with unquoted commas replaced by tabs |
| `screen` | Residual intensity, 0–254 | White pixels | One binary pixel per input byte |

Each message size is one byte. Seal the current frame only when adding
the next message would exceed 255. Every double quote toggles the export
state and is retained. Screening adds each tone to the residual, emitting
255 and subtracting 255 when it reaches that threshold, otherwise emitting
zero. The fourth job uses short flat bands whose tones have 255-step
residual cycles.

## Three schedules

- `direct` runs the whole application once. Export uses built-in split,
  count, replace and join operations.
- `strong` memoizes the same routines on exact pairs of incoming state and
  128-byte chunk. It reuses nonadjacent work and handles the last short
  chunk. The 32-byte status rows align with this control.
- `optimized` searches for the next occurrence of a 12-byte anchor within
  256 bytes. The distance proposes a word width. Exact shifted comparisons
  must verify at least two extra whole words and 128 extra bytes. Doubling
  followed by bisection finds the last matching whole word. On a miss,
  advance the probe by 128 bytes. Process pending literals together.

A repeated word alone does not justify skipping it. At word boundaries,
save the control, word index, running total and output offset. When control
recurs, determinism proves another traversal has the same ordered emission
and additive change. Multiply those effects by the remaining full cycles.
Process leftover words normally. Probe at most 16 words, half the copies,
and one word per 64 run bytes, taking the smallest limit. After a failed
cycle search, process the rest directly and defer probes for 1,024 bytes.
The state and all caches are local to one call.

## Costs and limits

For N input bytes, direct and jump take O(N) work. Chunk memoization
takes expected O(N) work under ordinary dictionary hashing. All three
use O(N) space including materialized output. The fixed-chunk cache
has at most ceil(N/128) entries. The jump method makes at most
floor(N/128) anchor searches. Each inspects a window of at most 267 bytes
and can trigger an initial comparison of at most 512 bytes. For a verified
run of R bytes, successful extensions cover at most R, the first failure
at most R, and refinements together at most that failed width. Input
verification remains linear even when few application steps are needed.

Slicing, state discovery, temporary output copies and joining fragments
all cost work. A short regime, a misleading nearer anchor or a long
state cycle can leave the full direct work plus overhead. Hidden counters,
side effects and output depending on absolute position require additional
state. The implementation receives a complete input, with no period hints.

## Example and checks

Starting at occupancy seven, eight 30-byte messages fill the first frame
to 247. Later full groups fill to 240. Five messages remain open.

```python
from trial import direct, strong, optimized

job = ("frames", 7, bytes([30]) * 1301)
expected = (150, 2423, bytes([247]) + bytes([240]) * 161)
assert direct(job) == strong(job) == optimized(job) == expected
```

Run `python3 -B check.py` beside `trial.py` with Python 3.10 or later.
The checks use seeds 1 and 2 and a separate scalar oracle. Printed byte
counts cover only inputs passed to application routines. They exclude the
discovery, cache and reconstruction costs incurred by each complete call.
