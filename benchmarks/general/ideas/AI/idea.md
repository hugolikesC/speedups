# Reuse a pure stage and watch one key during a pause

An ordered request is `(key, context)`. Compute `finish(prepare(key), context)`
for every request. Wrap only `prepare` in `Reuse` and keep the wrapper across
calls. The output order and every call to `finish` stay intact. In the examples
a label's width feeds different cursor positions, calibration moments feed
different sensor readings, and a cheapest vendor quote feeds different order
quantities. Even requests with different final answers can share work.

Use existing nonnegative 32-bit integer IDs that fully specify the input to
a deterministic, total, side-effect-free preparation. Values must be bounded,
immutable and usable by value. Use one instance per fixed configuration and
data version. Discard it when either changes. Calls are sequential without
reentry. Creating IDs by scanning arbitrary inputs could erase the benefit.
A mutable price list behind an unchanged ID would give wrong quotes.

## Decision and correctness

Eight buckets, indexed by the low three bits, each hold the last two distinct
insertions in FIFO order. Compare full keys before returning anything. An
active hit earns one credit up to four. Start at four. An active miss computes
and inserts, spending one credit if available. A miss at zero starts a pause
of at most 16 subsequent requests.

During a pause skip the table. Compare just the last inserted key, which
still points to a resident pair. On equality reuse its value and end the
pause at zero credit. Otherwise prepare directly without insertion. The
early wake consumes the benefit of that hit instead of also granting a
credit. Thus every reused value came from an equal key in this instance,
including after collisions, evictions and switches. No future requests or
phase boundaries enter the policy.

Setup writes 16 empty slot references. The wrapper retains at most 16
key/value pairs and one alias to the most recent pair, plus fixed control
state and the callback. A replacement needs one incoming value. The source
data and returned output list are common to the direct implementation.
There are no usage counters in the reusable wrapper.

## Two bounds for arbitrary contiguous intervals

Let N be requests, H all hits including wakes, and M table misses (inserts).
An interval can begin in any reachable state.

* **M <= H + 4 + ceil(N/17).** Positive-credit misses use at most four
  initial credits plus one per active hit. Charge each zero-credit miss
  followed by an early wake to that distinct wake. Remaining zero-credit
  misses occupy disjoint spans of 17 requests, except possibly the last
  span cut short by the interval end. In particular a switch to unrelated
  IDs permits at most five consecutive inserts and then one per 17 requests.
* If D distinct IDs occupy at most two per bucket, preparation calls are
  **at most min(N, 16 + 17D)**. In each bucket the first missed ID becomes
  newest. The next miss, if any, must be the other ID. Both then remain
  resident. Hence at most D misses, at most 16 bypasses per miss and up to
  16 inherited bypasses. For one repeated ID the bound improves to 17
  preparations since a fresh pause wakes on the very next request.

## Cost and break-even

Count N wrapper decisions and credit updates, P active bucket selections,
R slot reads with full comparisons, Q watch comparisons, and M insertions.
Each insertion allocates one pair, writes two slots, changes the alias and
may release one pair. The N finish calls are common. If corresponding
unit costs are g, p, r, q, m (including control, allocation and release),
and S is preparation cost saved on hits, break-even after setup is

    S > g N + p P + r R + q Q + m M.

Count setup too for a new instance. With A = p + 2r, P <= H + M, R <= 2P
and Q <= N, extra cost over direct is at most

    (g + q) N + (2A + m) H + (A + m) (4 + ceil(N/17)) - S.

If each hit saves at least 2A + m, the hit term is covered. For cheap
preparations or key materialization costs comparable to the work, keep
the direct function. These are operation counts and conditional cost
bounds. They imply no fixed elapsed-time guarantee.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. All four paths compare complete ordered outputs. The
always mode uses the same FIFO table without pauses. Sleep pauses without
watching. Each application has an independent cache per mode carried through
three phases of 512 requests each. The phases share the same key schedule
across applications for a controlled comparison.

| Preparation calls per 512 | Direct | Always | Sleep | Watch |
|---|---:|---:|---:|---:|
| Four recurring IDs | 512 | 4 | 4 | 4 |
| Unrelated IDs | 512 | 512 | 512 | 512 |
| Six different recurring IDs | 512 | 6 | 104 | 42 |

For all 1,536 requests per application, watch used 1,016 probes, 1,488
slot reads, 520 watch comparisons, 44 inserts and 88 slot writes. Always
used 1,536 probes, 2,629 slot reads, 522 inserts and 1,044 writes, with
36 fewer preparations. Watch saved 62 preparations over sleep at the cost
of 56 more probes, 77 more slot reads and 520 watch comparisons. The
unrelated phase alone saved no preparations and still paid 478 watches
and 68 slot reads. All three ended with 16 resident pairs.

Each preparation visits every source element once. Direct versus watch
visits were 98,304 versus 35,712 characters, 196,608 versus 71,424 samples,
and 49,152 versus 17,856 offers. Input setup builds 544 distinct fixed-size
records per application. Demo counters, data generation and validation are
separate from the policy.

**Hard negatives.** After four distinct misses, repeat a fresh ID followed
by 16 copies of ID zero, 30 times. Watch never probes zero and computes
514/514 requests. Always computes 37/514. Cycling three colliding IDs
also breaks the two-per-bucket recovery premise. Repeating the identity
function saves no source visits even with 511/512 hits.

The ingredients have precedents in memoization, set-associative FIFO
caches, saturating counters, backoff and last-value prediction. The point
of this experiment is to isolate the cost of watching one resident entry
and prove the miss bound even when that watch shortens a pause. No priority
or novelty claim is made.
