# Share the computation behind several reply lengths

Many readers have the same small immutable input but ask for different
amounts of its output. Look up the **input object before parsing it**.
Keep the longest reply as both the continuation and a ready answer. Spend
one more tuple slot on a shorter length so that two common display sizes
can alternate without repeatedly slicing. The first reader supplies the
trial entry using the actual reply, with no second copy for storage.

## Contract and correctness

`Prefix(prepare, step)(raw, n)` returns a flat tuple of the first n values.
Use one live instance per fixed computation and configuration. Calls are
sequential, non-reentrant and valid. The input is immutable bytes. Readers
can retain answers indefinitely and compare values and order. Object
identity of outputs and callback side effects must be irrelevant.

For nonempty requests, `plan = prepare(raw)` and value i is
`step(plan, i, previous_value)`, starting with `None`. Both functions are
pure and deterministic. Plans and values are immutable with bounded
retained size. They depend only on the given arguments. In particular,
the last value, its index and the plan must suffice to continue. Zero
length returns the empty tuple without preparation.

An identity hit implies the same plan because the entry holds a strong
reference to the original input. An equal copy can only cause a miss.
By induction on i, continuing after the last retained value generates
the same suffix as direct evaluation. A shorter slice is already exact.
The shorter slot never becomes the continuation. Eviction only removes
an opportunity for reuse.

Examples in `experiment.py` use ASCII caret columns after tab expansion
(no parsing cost), y coordinates of a line clipped to a shorter viewport
(fixed binary endpoints), and daily stock levels for different forecast
horizons (nine decimal fields). Rescaling a line to span n pixels violates
the contract. For a rise of 10, pixel 1 has height 5 over three samples
and 1 over eleven. Sharing by endpoints alone would be wrong.

## Admission and limits

* Bypass the cache before lookup above 128 input bytes or 96 output items.
  These are configurable retention limits. Use `Direct` for a producer
  known to give each reader a fresh copy or to have no repeat consumers.
* Search at most five entries by `is`, most recent protected first. A
  trial miss installs the prepared plan and reply just before the protected
  suffix of the list. Evict the oldest trial if full. On reuse move to the
  end and protect up to three entries. At that limit the oldest protected
  entry falls into the trial region. Hits never evict. Unused protected
  capacity remains available to trials. Every 20 consecutive eligible
  misses with protected entries releases one from protection to let a
  changed working set in. This is a heuristic, not a trained threshold.
* Return either stored tuple on an exact length hit. On growth stream the
  old prefix and new items into **one** new tuple, retaining the old maximum
  as the alternate. A different shorter length replaces that alternate
  with a slice. There is no payload hash, key tuple or input copy for lookup.

For capacity C and item cap L, lookups and list shifts cost O(C).
Keep C small. At rest there are at most C source references, C plans
and C(2L−1) answer positions, at most 955 positions by default. A request
can temporarily hold one more plan and reply. Returned values held by
readers and tuple allocation slack are outside this bound. Large plans
or values need their own byte limits before using this policy.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
Each application replays the same nine demand patterns with fresh caches,
372 requests and 10,184 output positions. All four methods compare full
ordered results. The checks also use independent formulas, count callback
invocations and exercise eviction, size boundaries and saved answers.

The table gives **preparations / step calls / tuple positions written**
per application. Direct recomputes. Whole is a ten-reply content LRU
keyed by (bytes, n). Plain keeps only the longest reply in a five-owner
LRU. Prefix uses the policy above. Whole and Prefix both allow up to ten
answer tuples, with different metadata and retained input costs.

| Pattern | Requests | Direct | Whole | Plain | Prefix |
|---|---:|---:|---:|---:|---:|
| Two shared inputs, varying lengths | 40 | 40 / 1384 / 1384 | 20 / 664 / 664 | 2 / 152 / 1104 | 2 / 152 / 784 |
| Same two amid 72 single uses | 96 | 96 / 1632 / 1632 | 96 / 1632 / 1632 | 84 / 1344 / 1632 | 74 / 704 / 752 |
| Lengths 1 through 64 | 64 | 64 / 2080 / 2080 | 64 / 2080 / 2080 | 1 / 64 / 2080 | 1 / 64 / 2080 |
| Four recurring lengths | 32 | 32 / 896 / 896 | 4 / 112 / 112 | 1 / 64 / 448 | 1 / 64 / 448 |
| Fresh equal copies | 24 | 24 / 960 / 960 | 2 / 80 / 80 | 24 / 960 / 960 | 24 / 960 / 960 |
| Change of active inputs | 42 | 42 / 1344 / 1344 | 6 / 192 / 192 | 6 / 192 / 192 | 25 / 800 / 800 |

The first row costs Prefix 77 source identity tests, 78 list slot writes,
two installs, two promotions, 32 endpoint updates and zero evictions.
Its 26 tuple builds write 152 new, 304 repeated prefix and 328 sliced
positions. Peak retained positions are 280 versus 152 for Plain and 416
for Whole. Whole makes 40 key tuples and 90 mapping operations. In the
mixed row Prefix pays 399 tests, 538 slot writes and 69 evictions.

The program reports each cost separately. `refs - steps - sliced` counts
old positions traversed during growth. Slot writes include shifts and
insertions. Table operations count get, move, insert and pop calls.
They do not estimate internal hash executions or bytes read. Python can
cache bytes hashes. Peaks are sampled after calls. Input construction,
output validation and instrumentation are outside the counts.

## When the trade pays

During one uninterrupted residency the work falls from one preparation
per nonempty request to one, and from the sum of lengths to their maximum
in steps. For the first row, the value of 38 preparations, 1,232 steps,
14 tuple builds and 600 position writes saved versus Direct must exceed
the cache bookkeeping, storage and extra iteration costs. These units
have different prices. Whole even writes 120 fewer positions than Prefix
there. No elapsed-time improvement follows from the counts alone.

A one-use scan of 32 tiny requests saves nothing and adds 145 tests and
140 slot writes. A six-owner cycle misses all 30 times. Increasing lengths
still require quadratic tuple writes. Excessive protection can delay a
phase change despite aging. Eight oversize calls in the limit trace all
bypass, preserving direct work with no cache probes.

The design draws on memoization, incremental sequence generation, small
associative caches and the probation/protection split of segmented LRU
and 2Q. This is a combination of known ideas with explicit operating
limits. No novelty claim is intended.
