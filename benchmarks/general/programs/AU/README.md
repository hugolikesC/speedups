# Sharing cycles across repeated schedules

Each job has one fixed schedule and a sequence of independent requests.
Clients can start in different states and ask for different numbers of
complete rounds. The result includes the end state, updated running total
and **all emitted bytes in order** for every request.

## Interface

`trial.cases(seed)` supplies four jobs. A job is
`(kind, limit, schedule, requests)`. Each request is a tuple
`(state, rounds, total)` with a nonnegative round count and integer total.
Use tuples of integers for schedules. Each round starts at schedule index
zero. The total never influences transitions or emissions.

| Kind | Input and state | Total and emitted bytes |
| --- | --- | --- |
| layout | Positive item widths at most the line width (1–255). State is used width. | Wrap before an item that would overflow. Add squared unused space and emit the completed width. Leave the final line open. |
| dither | Levels from zero to the positive scale. Residual starts in [0, scale). | Add each level to the residual, emit one if it reaches the scale and zero otherwise. Subtract the scale and count a lit pixel on each one. |
| dispatch | One eligibility mask per ticket with at least one set bit among the workers (1–256). State is the next worker index. | Scan cyclically from that index, count skipped workers, emit the chosen zero-based index and advance past it. |
| inventory | Signed stock changes of magnitude at most 255. Stock starts between zero and capacity. | Clamp after each change. Count unfilled units. Emit a pair for each shortage or overflow, with tag 0 or 1 respectively followed by the magnitude. |

For example, two clients render the same repeated grayscale level.

```python
from trial import direct, strong, optimized

job = ("dither", 4, (3,), ((0, 10, 10), (3, 8, 0)))
expected = (
    (2, 17, bytes((0, 1, 1, 1) * 2 + (0, 1))),
    (3, 6, bytes((1, 1, 1, 0) * 2)),
)
assert direct(job) == strong(job) == optimized(job) == expected
```

## Methods and limits

- `direct` executes each application loop in full.
- `strong` caches fused eight-round blocks by entering state and remainders
  by state and length. When a block returns to its entering state, repeat
  its entire gain and output at once.
- `optimized` follows one-round transitions until a state repeats or reaches
  a known cycle. Each new cycle stores its states, cumulative gains, byte
  offsets and one ordered tape. Every rotation shares that record. From
  cycle position i with n rounds left and period p, compute
  `q, j = divmod(i + n, p)`. The gain is `q * sums[p] + sums[j] - sums[i]`.
  The same boundaries select the output, including any partial tapes.

Both caches are local to one call. Both methods directly execute fewer
than eight rounds. Cycle discovery probes at most 32 rounds per request,
caching each newly evaluated transition. After two unsuccessful searches,
only previously indexed cycles get jumps. This limits fruitless exploration
on short, drifting stock histories but can miss later opportunities.

For R requested rounds, direct executes R schedule passes. The block method
looks up up to one block per eight rounds, evaluates misses and handles
remainders. Cycle setup evaluates each visited state once and indexes each
cycle state once. A known cycle takes constant control work per request,
assuming word-sized arithmetic and ordinary dictionary costs. Add the
cost of producing the bytes in all methods. Storage includes the cached
states and labels, temporary output pieces and final results. Dense output
can dominate. No state survives between jobs.

## Replay

Run `python3 -B check.py` here with Python 3.10 or later. It checks both
seeds, short and long cycles, empty outputs, boundary states and saved
answers against a separate event-by-event implementation.
