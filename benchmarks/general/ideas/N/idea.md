# Jumping across changing states in integer pipelines

An editor moving a light from 0 to 3,200 can compute hundreds of distinct frames from a single ramp. A dispatch queue accumulating four orders per tick has the same property. **A repeated state is unnecessary if we can prove how the state changes.** This experiment uses ordinary arithmetic in the stage rules to discover such intervals, then passes exact arithmetic progressions between stages.

In an eight-line dispatch simulation the direct loop made 79,872 rule calls. The jump evaluator made 198 ordinary calls and 107 additional calls on pairs of integers. All 2,048 output values, 39 final states and 39 accumulated charges agreed. The counts measure work in this implementation. The extra calls are more expensive and no elapsed times were measured.

## Try it

Use Python 3.10 or later. Run `python3 -B experiment.py` for the comparison, add `--details` for the counters and run `python3 -B check.py` for the independent checks.

```python
from experiment import run

def meter(balance, units):
    end = balance + units
    return end, end, end

graph = ((meter, 0, (0,)),)
(states, charges, rows), work = run((3,) * 100, graph, (1,))
assert states == (300,) and charges == (15150,)
assert rows == tuple((3*i,) for i in range(1, 101))
assert (work.scalar, work.probes) == (1, 1)
```

## Contract

The source is an available batch of integers, indexed by tick. Its column is 0. Nodes numbered from 1 form an acyclic graph in execution order. Each entry is `(rule, initial_state, parent_ids)`. A rule takes its private state and the current tick's parent values and returns a tuple of three plain integers, the next state, output value and signed charge. Parent and sink IDs may repeat. The result contains every final state and total charge in node order, plus a dense tuple of rows in tick order and requested sink order. Empty inputs leave states unchanged. No state or cache survives between runs.

Use the jump modes only with deterministic, side-effect-free rules over exact integers. Allowed expressions use addition, subtraction, unary minus and multiplication by literal or captured integer constants. Branches can use ordinary comparisons, truth tests, short circuiting and `min` or `max`. Use comparison results for control flow only, as in `1 if x > 0 else 0`. State must be explicit. Exclude type or identity tests, inspection of arguments, indexing by a varying value, division, rounding and products of varying expressions.

The caller supplies this contract. Checking the first result cannot prove arbitrary Python code follows it. For example, a branch on `isinstance(x, int) and x > 10` hides the threshold from the arithmetic probe. Use the direct loop for opaque rules.

## How the proof works

1. Encode each column as runs `(length, first, step)`. Join parent streams in time order, stopping at their earliest run end. For a node, evaluate one ordinary tick. If inputs are constant and the state is unchanged, that result repeats throughout the interval.
2. Otherwise let `d = next_state - state`. Propose state `state + t*d` for local ticks starting at zero. Run the same rule on pairs representing this line and each input line. All supported arithmetic preserves the exact coefficients.
3. Each comparison records the difference of its operands as `a + t*b`. Preserve its sign, including ties. If it starts at zero and moves, allow only tick zero. When the signs of nonzero `a` and `b` oppose, stop before tick `ceil(abs(a)/abs(b))`. On the common allowed prefix every visited branch is unchanged, so no unvisited branch can become necessary.
4. Check all three starting values. Require the computed next-state slope to equal `d`. Then the next state at tick `t` is exactly `state + (t+1)*d`, proving the proposal by induction. If the slope fails, keep only the ordinary tick. For example, adding an increasing input to a running balance generally produces a quadratic trajectory.
5. For a certified length `k`, advance by `k*d`, append the output progression and add `k*c + dc*k*(k-1)//2` for the charge line `c + t*dc`. Merge adjacent pieces only if every point fits one progression. An isolated point can adopt the connecting slope. Topological induction gives the full result, even when branches change at different ticks. No stage has to wait for the entire graph to repeat.

## Evidence

All histories use 2,048 ticks. The first three have five constant source runs. Dispatch feeds eight independent four-station lines the same arrival schedule, with immediate handoff and an end-of-tick backlog charge. Lighting ramps, scales and clips eight channels and returns each intensity and their sum. Pagination compares eight page heights, charges unused space on closed pages and returns all page numbers and their maximum. Sweep feeds lighting a different target on every tick.

| Case | Stages | Direct calls | Memo misses | Fixed calls | Jump ordinary + probes | Output cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dispatch | 39 | 79,872 | 42,615 | 43,095 | 198 + 107 | 2,048 |
| Lighting | 31 | 63,488 | 36,610 | 48,456 | 380 + 254 | 18,432 |
| Pagination | 23 | 47,104 | 2,701 | 17,308 | 1,305 + 525 | 18,432 |
| Sweep | 31 | 63,488 | 63,262 | 63,262 | 47 + 46 | 18,432 |
| Shuffled arrivals | 39 | 79,872 | 23,602 | 67,979 | 79,872 + 0 | 2,048 |
| Oscillation | 32 | 65,536 | 64 | 65,536 | 65,536 + 122 | 18,432 |
| Noisy head | 39 | 79,872 | 42,110 | 42,482 | 750 + 106 | 2,048 |
| Noisy ends | 39 | 79,872 | 42,206 | 43,314 | 79,872 + 0 | 2,048 |

`direct` processes each tick in order. `memo` uses the same loop with a fresh 256-entry LRU per node, keyed by exact incoming state and parent values. Each visit performs a lookup. Sweep alone makes 63,488 lookups, inserts 63,262 entries, evicts 55,326 and clears the last 7,936. `fixed` uses the same progression storage as `jump` and skips only fixed points under constant inputs. The checker independently builds dense columns, counts actual calls and checks conservation of work, light totals and page space.

## Costs and refusal

The jump policy reads 16 source items near each end and 16 in the middle. It declines batches under 48 ticks or two samples with at least four changes of slope each. It attempts a proof only with at least eight ticks left. Three consecutive proofs shorter than four ticks start a 16-tick pause after each further short proof until a longer one succeeds. A column in the first half with multiple uses and more than one run per four ticks switches the remaining graph back to scalar execution. This streams the still-needed columns without repeating completed actions. `force` disables admission and the graph switch, keeping the local probe policy.

A constant input can drive the recurrence `next = 1 - state` forever. Skipping based on the input alone loses the alternating outputs. In the oscillation case jumping added 122 probes and saved zero calls. Switching limited peak live spans to 1,025 versus 13,312 in forced mode. Memoization exploited this tiny cycle with 64 rule calls and 65,536 lookups. Conversely the noisy ends fooled admission into refusing an opportunity worth 1,678 ordinary calls and 106 probes in forced mode. Shuffling preserves the exact dispatch histogram and breaks the long runs.

The source pass reads every item of a used source. Counting consumers and releasing columns each takes work linear in graph size. For bounded fan-in the alignment work scales with the sum of parent run counts over edges. Each compressed ordinary call offers one output piece for merging. In dispatch, 47 dependency and sink links, 171 aligned parent spans, 12 parent advances within intervals, 535 arithmetic objects, 107 traced guard comparisons and 41 crossing divisions accompany the rule calls. The source and stages offer 2,246 pieces, merge 2,117 and store 129 spans in total, with 22 live at peak.

The peak excludes transient arithmetic, source data and the returned rows. Fragmented columns can require linear storage per live stream. The dense result always costs one cell per requested sink per tick plus one row per tick and two totals per stage. Integer operation costs grow with operand width.

For equal ordinary call cost `C`, probe cost `P` and extra bookkeeping and delivery cost `B` relative to a baseline, break-even requires `saved ordinary calls * C > probes * P + B`. Against the fixed control on pagination the allowance is 16,003 saved calls for 525 probes plus overhead. Against memoization only 1,396 ordinary calls separate them, and the lookup costs also matter. Very cheap or fused direct rules may win.

This combines familiar ideas from delta and run-length encoding, discrete-event simulation, symbolic loop acceleration and guarded execution. Carrying a slope resembles forward-mode automatic differentiation, but here a branch bound and recurrence proof establish exact discrete values. No novelty or universal performance claim is intended.
