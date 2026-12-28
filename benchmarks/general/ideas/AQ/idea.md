# Reusing ordered results between observed endpoints

A query has an immutable family ID and one ordered integer parameter.
Two ordinary calls can certify every intervening value, even when the
solver takes different branches. Keep the last useful interval available
throughout a burst of unrelated work. Temporarily stop learning after
four misses. This trades some opportunities to discover new intervals
for a bound on unsuccessful discovery work.

## Contract

For fixed family f, let F(x) be a deterministic, side-effect-free solver
returning an immutable tuple. Value and order matter. Object identity
does not. The family ID must identify **all** other inputs, including data
versions and tie rules. Never recycle it with changed data in a live engine.

Supply a bounded tag function T. For every valid a <= b, if T(F(a)) and
T(F(b)) are the same integer, then F(x) must equal F(a) for **every**
valid a <= x <= b. Returning None permits only exact point reuse. A scalar
that is monotone and changes strictly whenever the answer changes suffices.
Endpoint equality alone fails for the parity function at 0, 1, 2.

The two slots start empty. An observed point certifies itself. A matching
family and tag let the engine widen an interval to include the new point
by applying the contract to its outer endpoints. Otherwise it replaces
only the trial slot. Hits promote the matching slot. Induction thus proves
every reuse, independently of scheduling. There are no speculative solver
calls, predicted ranges or scans of the future stream.

### Three ways to prove the contract

* **Reachability.** Enable directed edges whose costs are at most x.
  Return vertices reachable from vertex zero in increasing ID order.
  The sets are nested, so equal cardinalities force identical ordered
  tuples. In family zero the edge from 1 to 10 becomes eligible at 75,
  yet all limits from 64 through 95 still return vertices 0 through 31.
  Returning traversal order instead would invalidate this proof.
* **Paragraph layout.** For a nonempty sequence of positive word widths,
  greedily fit consecutive words up to x, placing an oversized word on a
  line by itself. Return exclusive line ends. Pad the ends with the word
  count n. Each coordinate is nondecreasing in x, since moving the start
  right or increasing the limit cannot decrease the furthest feasible end.
  Induct on lines. Equal sums of n minus each end force agreement in
  every coordinate. The first occurrence of n marks the final line.
  The tag declines beyond 16 lines. Line count alone fails for four
  widths of 2 at limits
  4 and 6, which give (2, 4) and (3, 4).
* **Packing.** Choose a subset of positive integer weights within budget x.
  Maximize utility, then minimize weight, then maximize the ID bit mask.
  Return utility and selected IDs in increasing order. Equal optimal
  utilities suffice. Every newly feasible selection weighs more than the
  old budget, so it loses a utility tie. Preferring heavier selections
  instead would break this argument.

## Cost and switches

Each request checks the protected slot, even while paused. Otherwise an
active request probes the trial slot. On a miss, solve once, compute one
tag and inspect at most two records for widening. After four consecutive
active misses, bypass trial checks and learning for 28 requests. Any hit
resets the policy. The constants illustrate a fixed discovery budget.

* A run of L requests without hits admits at most
  `4 * (L // 32) + min(4, L % 32)` learning attempts. The miss pattern
  is four attempts and 28 bypasses, possibly starting mid-cycle.
* A protected return hits immediately. A new identical request repeated
  continuously hits by request 30. At worst 28 bypasses separate the
  start from the two needed active attempts, or separate those attempts.
  One pause can forgo at most 28 direct-call savings during that pause.
  Missed training can cost further opportunities afterward.
* Relative to direct execution, even adversarial switching adds at most
  one gate, two slot tests, two interval tests, one tag (at most 16
  reductions here), two matching attempts and one record change per
  request. Widening also takes two endpoint comparisons. No extra solver
  calls. Intermittent hits can keep discovery active indefinitely.
  The bounds count operations on bounded-size integers. Two retained
  answers plus fixed metadata cost O(maximum answer size) beyond solver
  scratch. Eviction can release a whole answer. Count that cost separately
  when the caller does not retain replies.

Break-even requires the cost of the omitted solves, including their output
construction, to exceed all control, tag and retention costs. For the
32 distinct levels below, there are 30 saved solves against 32 gates,
3 trial probes, 31 occupied slot checks, 31 interval tests, 2 tag calls,
4 matching attempts, one install, one widening and one swap. Layout adds
32 tag reductions. Cheap solvers or short stable runs can lose.

## Replay and evidence

Use `python3 -B experiment.py` and `python3 -B check.py` from this
directory with Python 3.10+. Setup builds 66 immutable families per
application (64 vertices, 61 to 64 words, or 12 items each). Each policy
starts empty on the same requests. The harness compares every ordered
answer to a direct solve. Data generation, retaining the result streams
and equality checks are outside the solver and cache counts.

Solver calls per application follow. Triples are graph / layout / packing.
`memo` uses an unrestricted exact dictionary. `exact` uses two point slots.
`always` enables interval learning without pauses. `gated` is the full method.

| Stream | Direct | memo | exact | always | gated |
|---|---:|---:|---:|---:|---:|
| Distinct, endpoints first | 32 | 32 | 32 | 2 | 2 |
| Scattered unique levels | 97 | 97 | 97 | 97 | 97 |
| Same levels grouped by locality | 97 | 97 | 97 | 77 / 46 / 28 | 97 / 54 / 51 |
| Abrupt switches | 222 | 78 | 222 | 82 | 111 |
| Unrelated families | 64 | 64 | 64 | 64 | 64 |
| Increasing levels | 96 | 96 | 96 | 96 | 96 |
| Repeats aligned with pauses | 96 | 5 | 13 | 13 | 96 |

On the switch stream, two unrelated stretches interrupt a known interval
and a new three-level cycle. Direct versus gated visits were 35,694 vs
17,883 for graph traversal, 13,710 vs 6,922 for layout, and 121,326 vs
59,321 for packing. Gating took 222 gates, 23 trial probes, 240 occupied
slot checks, 114 interval tests, 20 tag calls, 17 installs, 3 widenings
and 3 swaps. The layout tags folded 244 ends. Always learning required
82 tag calls and saved another 29 solves. Exact memoization stored 78
entries and made the fewest calls on this stream.

On unrelated work, gating reduced tag calls from 64 to 8, with 56
bypasses and no solver savings. A strictly increasing stream can widen
intervals continually without ever hitting. The last stream repeats four
unrelated misses followed by 28 copies of a new key. All copies land
inside pauses. There is no bounded total regret against always probing.

The printed counters include emitted result entries, dictionary lookups,
gate and trial visits, occupied slots, interval tests, bypasses, hits,
tag calls, folded elements, slot comparisons for learning and record
changes. Solver visits count popped vertices, inspected edges and final
vertex scans for graph work, words for layout, and initialized table cells,
capacity transitions and mask tests for packing. Units differ by solver.
These are algorithmic counts, with no clock or runtime claim.

The design combines familiar memoization, monotonicity arguments,
parametric optimization, protected cache entries and backoff after
misses. It makes no novelty claim.
