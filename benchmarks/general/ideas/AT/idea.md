# Share checkpoints across differently sized views

Many callers can sample the same deterministic process at different positions.
For example, an animation preview requests frames, a text viewer requests
parser states in a window, and a planning dashboard requests weekly queue
totals. In all three, a state at position 80 is reusable even if no two
callers ever ask for the same complete view.

## Contract

`Shared(start, step).sample(key, points)` returns the tuple of states at
the requested nondecreasing positions, in order, including duplicates.
An empty request returns `()`. The recurrence is

    x[0] = start(key)
    x[i+1] = step(key, i, x[i])

Use plain nonnegative integer keys and positions below 2³¹ and a tuple of
positions. A key identifies the entire input and version under fixed callbacks.
Calls are sequential. Callbacks are pure, total and deterministic. All state
is immutable, bounded in size including references, and sufficient to resume.
Callers observe values only. A changed document needs a fresh key or cache.
A trajectory integrating with step size 1/n for each n fails this contract.
Its state at index 1 can change when the requested sample count changes.

## Algorithm and proof

Use K lanes indexed by key modulo K. Compare the full key. A first miss
leaves a pending key and runs directly, preserving the resident. Another
miss for that same key in that lane admits it. A different miss replaces
the pending key. This declines one-off scans without forecasting the stream.

For an admitted key, keep the largest position H and its state, the most
recent answer position and state, and a grid at 0, d, 2d, … through H.
Choose d as the smallest power of two with H < S d, with S a power of two
at least 2. At most S grid entries fit. Initially H = 0 and d = 1.

* To extend, thin the grid by the integer ratio of new to old stride.
  The retained entries are exactly the new multiples through the old H.
  Continue from the exact old H, saving at the next absolute multiples
  and finally at the requested position. Even an off-grid H needs no replay.
* For earlier positions, take the later of the grid predecessor and the
  most recent answer if it is feasible. Replay the recurrence to the target.
  The frontier itself is available directly.

Induction on the recurrence gives the same states as a fresh sweep. A
lookback costs at most d−1 transitions. During a residency all frontier
extensions together cost exactly the final H. Within any nonempty request
the previous point is always feasible, so the sum of transitions never
exceeds that request's last position. No future requests are examined.

## Work and limits

Construction initializes two arrays of K entries. Between calls there are
at most K(S+2) state references and O(K) keys and metadata. Thinning
temporarily needs O(S) extra references. A reply of m states needs O(m)
space and writes, including the temporary list and final tuple. Only the
test harness retains reply histories. Each nonempty call takes one lane
probe, O(m) decisions and the actual transitions. Every appended checkpoint
costs O(1) amortized. Eviction or thinning releases at most S grid references
and thinning copies at most S. The stride doubles at most 31 times per
residency in this domain. The grid is dense below S until a larger request
coarsens it.

`Direct` sweeps once to the final point of each view. `Exact` caches complete
immutable replies by (key, points) with LRU eviction, skipping oversized
views. Its point tuples cost O(m) to hash per dictionary operation, with
possible equality checks. Both caches allow 136 retained state references
in the demo (K=4 and S=32). Exact also retains point tuples. Counts of
references do not imply equal bytes.

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
Every complete reply is compared. These are transition calls, with no
elapsed-time inference.

| Synthetic input | Views | States returned | Direct | Exact | Shared | Peak Shared refs between calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Motion previews | 192 | 864 | 25,536 | 25,536 | 3,932 | 128 |
| Quoted field windows | 128 | 800 | 33,020 | 33,020 | 3,704 | 68 |
| Weekly queue reports | 108 | 1,026 | 7,182 | 3,591 | 1,536 | 102 |
| Growing dense prefixes | 32 | 528 | 496 | 496 | 31 | 34 |
| One-off inputs | 48 | 144 | 3,024 | 3,024 | 3,024 | 0 |
| Alternating colliding keys | 48 | 144 | 3,024 | 126 | 3,024 | 0 |
| One distant outlier | 27 | 417 | 1,440 | 1,040 | 1,424 | 19 |
| Identical long views | 16 | 2,048 | 2,048 | 128 | 1,824 | 19 |

The printed counters separate starts, transition steps, sweep spans
(including empty spans), newly emitted states, probes and cache maintenance.
Grid writes comprise installs, appends and slice copies. Releases count old
grid references at thinning or eviction. Each extension updates the frontier
and each admitted or resident call saves one cursor. Exact reports total
points presented to lookups, hits, installs and evictions.

For motion, the cost of 21,604 avoided steps and 184 avoided starts must
exceed all additional work, including 192 probes, 860 point decisions on
cached paths, 220 extra spans, 788 grid reads, 348 grid writes, 244 grid
reference releases and metadata updates. Cheap callbacks can lose even with
fewer transitions. On one-off inputs, probing and remembering misses are
pure overhead. Alternating keys 0 and 4 never get admitted. A single
position 1,024 widens the stride to 64 and spoils repeated scans of 1…16.
For identical long views Exact returns the saved tuple directly.

This design draws on memoization, checkpoint and replay, direct-mapped
caches, admission on repeated access and geometric downsampling. The
experiment examines how these familiar techniques interact under shared
demand. It makes no novelty claim.
