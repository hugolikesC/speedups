# Skipping decisions while priorities drift

`improved(payload)` accepts an operation, initial state and runs of
(action, nonnegative count). It returns the final state, integer tally
and ordered bytes. Actions, state and counts have the same integer
semantics as the original tank, print and dispatch operations. Each call
builds and releases its own working data.

The useful object to repeat is a sequence of **decisions**. Sometimes
the state at the end of a block is its starting state plus a known
translation. If every comparison along the block still holds after
translation, its events can be issued again. For each linear inequality
one integer division gives the last safe repetition. Take the earliest
limit, update the state by arithmetic and resume at the new boundary.
A full state return is the special case of zero translation.

This extends the original cycle replay and uses the rival's threshold
jumps, credit differences and period test. It also uses standard direct
addressing and packed bit counting. The proofs below depend on the
transition equations. This implementation supplies a specialized block
rule for each model. Inferring these rules from an opaque callback is
outside its scope.

## Dispatch with moving credits

Let D be the sum of the three positive weights. At decision time, after
depositing the weights, store the differences u = x − y and v = x − z.
The sum of all credits is conserved after each debit, so these two
differences determine the final credits once the next deposit is undone.
The previous winner only affects the tally.

**Rotations.** Take any pair in increasing worker ID order. Ignoring
debits since the start of the block, its projected gap at position t is
g + t d, where d is the weight difference. As long as it stays in the
same one of the bands [−D, 0) and [0, D), its relative order stays fixed.
One debit to the higher priority worker makes the other worker win that
pair. At −D the lower ID wins the tie after the debit, which explains the
asymmetric endpoints.

Apply this test to u, v and v − u. Workers with equal debit counts follow
their initial priority order. Any worker with one extra debit loses to
every worker with the smaller count. By induction the sorted order repeats
in triples, with a possible partial triple at the end. If e denotes the
offset in a band, the permitted number of positions for d positive is
1 + floor((D − 1 − e) / d). For d negative use 1 + floor(e / (−d)).
Zero drift imposes no limit. Full triples debit everyone equally. Subtract
the individual debits for the tail. Outside these bands the algorithm
can take a literal step and retry, then return to scalar decisions.

**Consecutive wins.** For highly unequal weights a different block is
useful. The winning margin over each opponent falls by D minus the
weight difference on every consecutive win. Subtract one from a margin
requiring strict priority. The smaller of the two integer bounds gives
the exact streak length, capped by remaining work.

The choice between these rules and a scalar loop is heuristic. With at
least 32 steps in both the run and nominal period, weights spanning at most
D/64 invite rotations and a maximum weight of at least 15D/16 invites
streaks. Neither threshold establishes correctness.

**Exact returns and totals.** As in the rival's period test, a return
requires the length times each weight to be divisible by D. Check the
differences after D divided by the common gcd of the weights when enough
steps remain. Only an observed return permits exact cycle replay. A saved
prefix of r jobs containing p zeros and q ones debits worker two exactly
r − p − q times. This recovers the residual credits without choosing
those winners again.

To count switches, pack up to 65536 jobs into an integer, one per byte.
XOR with a shift of eight bits. Each nonzero difference is 1, 2 or 3.
Population count counts 3 twice, so subtract the count of adjacent set
bit pairs. The six unused bits per byte prevent cross-byte pairs.
Correct the comparison against a phantom zero and include the incoming
worker unless it is the initial sentinel. Keep one copy of each exact
cycle in this trace. Each extra copy contributes its internal changes
and one last-to-first comparison. The compact trace and the expanded
output therefore agree even at run boundaries.

## Two other block rules

**Tank.** At inflow f, consider a high crossing of depth H in [20, 20+r)
with speed f − r, where 1 ≤ r ≤ min(f, 7 − f). After t speed increases
the depth is H + tr − t(t+1)/2. It stays at least 20 through step 2r − 1
and reaches H − r at step 2r. The speed is now f + r. Coast for
h = floor((H − 9)/r) more steps to reach L = H − (h+1)r in [9 − r, 8].
The low crossing mirrors this path with decreasing speed and the same
coast length. The bottom is at least 9 − r − r(r−1)/2, positive since
r ≤ 3. No floor correction interrupts the return. A low crossing can
also start the cycle. The code slices speed bytes for the ramps, uses
prefix sums of squares for energy, and computes at most two partial
phases after all full cycles. Other starting states use literal speed
changes and exact coasting to the next possible threshold.

**Printing.** For 4-bit gray, two errors in [−7, 7] give a corrected
level in [−7, 22]. Subtraction of 15 at level 8 or higher preserves the
error interval. The key 15 times the latest error plus the older error
ranges from −112 through 112. Python's negative indexing maps these
bijectively onto 225 slots. Output positions distinguish runs, and a
return supplies the exact pattern and the residual pair from saved
errors. This needs at most 225 literal steps per run after entering the
square. It trades the rival's doubling-window search for a table and
one saved error per observed step. Errors outside the square use literal
steps until entry.

## Work and limits

These are checked examples. All dispatch examples start at zero credits
with no previous winner.

| Constant action | Work before materializing output | Required bytes |
| --- | --- | ---: |
| Weights (10001, 10000, 9999), 12000 jobs | One rotation interval containing 4000 triples | 12000 |
| Weights (100000, 1, 1), 10000 jobs | One winning streak | 10000 |
| Weights (509, 503, 2), 800 jobs | 800 scalar choices | 800 |
| Inflow 4, depth 20, speed 3, 2600 ticks | 100 cycles from one crossing formula | 400 |

In the first row the largest undebited gap reaches 24000, below D = 30000.
The credits never return during the run. Both existing cycle searches
execute all 12000 decisions. In the third row all methods need the full
decision stream. The extra tests and packed tally can lose to the rival's
fused loop. Tiny runs, long transients and frequent crossings also limit
reuse. The method takes linear work in the worst case under fixed-width
arithmetic. It still constructs every output byte. Printing counts lit
dots in the finished buffer. The expanded dispatch pieces, compact trace
and final conversion can together require several output-sized buffers.
These decision counts establish no elapsed-time advantage.

The same guard calculation applies to a conveyor scanner whose position
advances at a fixed rate. Each bin has an interval of positions, a fixed
event code and a charge per tick. Compute the first crossing by division,
emit that many codes, multiply the charge and carry the exact overshoot
into the next bin. Unexpected sensor input must end the block.

## Reproduction

Run `check.py` under Python 3.10 or later with the reviewed `trial.py`
and `competitor.py` as its two positional arguments. It checks both
visible seeds, threshold and partial-cycle boundaries, all 225 ordinary
error pairs at each gray level, priority ties, extreme imbalance and
packed tally boundaries. It compares the complete reply and exact types
of every method to direct execution.
