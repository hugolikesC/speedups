# Skip clipped updates with a shared checkpoint

For a batch of independent queries, a short stretch of updates can force
every state to the same limit. Find that boundary from cheap bounds, then
replay just the remaining updates to recover each distinct final value.

## Input and output

`trial.cases(seed)` returns four synthetic jobs. Each job is a tuple
`(kind, cap, requests, rows)`. A request is `(key, initial)` with an integer
initial value in `[0, cap]`. Capacity is a positive integer. Process rows
in order, clamping **after every addition** to that interval. Return the
tuple of final states in request order, including duplicates.

| Kind | Request key and row | Increment and cheap bounds |
| --- | --- | --- |
| `exposure` | Pixel index, `(bias, scale, mask_bytes)` | Add bias plus the nearest integer to `scale * mask_bytes[key] / 255`. Nonnegative scale gives bounds from bias to bias plus scale. |
| `queues` | Byte queue ID, `(service, arrivals_bytes)` | Add that ID's arrival count and subtract service before clipping. Bound the count by zero and the total number of arrivals. |
| `wrap` | Positive panel width, `(direction, text)` | Move by the signed number of wrapped lines, rounding length divided by width up. Use the narrowest and widest requested panels for the extrema. |

Masks cover all requested pixels. Service is nonnegative, text uses
single-column ASCII characters, and direction is +1 or -1. The fourth job
uses exposure edits whose bounds span both signs, challenging the proof.

## Methods

`direct` replays each request. `strong` propagates one interval enclosing
all requests forward from the smallest and largest initial states. At each
row it adds the lower and upper bounds respectively and clips both. Each
singleton is an exact checkpoint. Only rows after the latest checkpoint
need individual replay.

`optimized` searches backward through at most 64 rows. It maintains a
separate candidate boundary for each limit. Initially both boundaries are
at the end and both counters are zero. Given capacity C, the upper proof
requires input at least C − up. The lower proof requires input at most down.
Prepending a row bounded by [a, b] increases up by a and decreases down by b.
This follows because clipping preserves a lower threshold in (0, C] and
an upper threshold in [0, C). A counter reaching C proves its boundary
for all possible earlier states. A negative counter makes its requirement
impossible, so restart just that search with zero at the boundary before
the current row. Replay includes every row after the proven boundary.
Single requests and unsuccessful searches use direct replay.

For example, from any state in [0, 10], three changes each in [4, 6]
force 10. A following change of −3 gives 7. The backward upper search
restarts before −3 and proves 10 after three more bound reads. Clamping
only the final sum would be incorrect.

## Costs and limits

For Q requests and N rows, direct performs QN individual updates. Forward
checking reads N bounds. The backward search reads at most min(64, N).
Both then perform Q times the remaining row count R in individual updates.
An individual queue update scans the arrivals with `bytes.count`. All
bounds take constant time per row after setup. The forward method scans
initial values and both proof methods discover wrap width extrema.
Including result creation, temporary arrays and a tuple slice of the tail,
space is O(Q + R) references. No state survives between jobs.

These examples deliberately include a fade, an overnight drain and a long
scroll, each followed by edits that produce varying answers. Loose bounds,
small batches or distant checkpoints can make checking extra work. The
method requires ordered, immutable input and only final values. It cannot
discard observable intermediate effects or coupled state transitions.

Run `python3 -B check.py` here for differential replay, saved answers and
exhaustive short interval checks. A minimal invocation is

```python
import trial

job = trial.cases(1)["second"]
assert trial.optimized(job) == trial.strong(job) == trial.direct(job)
```
