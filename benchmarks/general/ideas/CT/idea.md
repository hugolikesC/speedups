# Reusing a result across comparison boundaries

A function may consult hundreds of thresholds while only two bounds per
parameter are needed to certify its answer. Store one box and one answer.
On a miss, execute the function once, recording those bounds. Two paths
that produce the same integer can sometimes share a larger certificate
even when they take different branches.

```python
from experiment import Reuse

def classify(x, y):
    return int(y >= 1) if x < 0 else int(y < 0)

f = Reuse(classify)
assert [f(-1, 0), f(0, 0), f(-6, 0), f(0, -1)] == [0, 0, 0, 1]
```

The first two executions prove the whole strip `y == 0`. The third call
crosses back to the other branch without executing it. The fourth lies
outside the strip and must run.

## Caller contract

Wrap a deterministic, terminating, fixed-arity function of built-in
integers. Bind fixed data in a closure. Rebuild the wrapper if that data
changes. The only permitted uses of a changing parameter are explicit
order or equality comparisons with an ordinary integer, in either operand
order. Thresholds can depend on fixed data and previous comparison
results. No thresholds, monotonicity declarations or sample inputs are
required from the caller.

Return immutable values constructed independently of the parameters except
through those comparisons. Reusing an equal object must be acceptable.
Calls are sequential, without reentry or observable side effects. No
arithmetic on parameters, tests of identity or type, implicit truth tests,
comparisons between parameters, leaking a parameter into the result or
external state, or dependence on untracked inputs. The wrapper cannot
verify all these restrictions. For example, wrapping `lambda x: x` would
return the recording object. The demonstration counters are observers
that never affect program decisions.

## Proof and policy

Each parameter starts with the unbounded interval. Record `x < c` by
tightening the exclusive upper bound to c on success or the inclusive
lower bound to c on failure. Negation and the cut at c + 1 give the other
orders. Equality uses at most two cuts, retaining only the observed side
for an unequal value. Python integers do not overflow. Infinity is used
only as an endpoint.

Induct over the executed comparisons. Every point of the resulting box
reaches the same next comparison with the same threshold and the same
truth value. Thus every point produces the same complete answer.

On a miss let k be the first failed axis. Join only if both answers are
exact built-in integers of equal value and their k intervals touch.
Span those intervals, intersect all other axes, and reject the join if
the new point would be lost. Each point in this box belongs to at least
one input box, so the certificate remains valid after any number of
joins. Joining can discard coverage. Taking the full bounding rectangle
in the example would wrongly include `(0, -1)`. Even in one dimension,
equal answers at -1 and 1 do not settle `int(x == 0)` at zero.

A failed join simply installs the fresh box. Tuple results get ordinary
path reuse without output scans. After three consecutive traced misses,
a fourth miss clears the cache and runs directly, as do the next 16 calls.
Any hit resets the streak. This limits sustained all-miss traffic to
three recordings per 20 requests plus a final partial cycle. The pause
can miss a sudden return of locality.

## Cost

For d parameters there is no training pass. Setup stores a callable and
constant bookkeeping. A hit tests at most d intervals. A traced execution
adds d recording objects, one bound update per cut, then d interval pairs.
For C parameter comparisons there are C to 2C cuts. A join attempt checks
one integer answer, then at most one endpoint pair per side, a shallow
copy of d references and at most d - 1 intersections. The cache retains
one answer and 2d endpoints. Temporary storage is O(d) beyond the called
program and its result. These costs count integer operations. Very large
integers also incur their bit costs.

Break-even requires the ordinary work avoided on hits to exceed dispatch
on every call, interval probes, extra recording and maintenance on misses.
A Python comparison method can cost much more than a plain integer test.
Counting fewer application comparisons alone cannot establish elapsed
speedup. A single cheap threshold test can lose even with frequent hits.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10 or later. Each run starts cold. The harness checks every complete
ordered output against direct execution. Shared data construction builds
a 160-stop graph, 240 word widths, 384 sensor samples and 256 sorted keys.
The inputs, reference outputs and counters belong to the test harness.

The table counts application comparisons against inputs. Exact memoization
does one dictionary lookup per point and one insertion per distinct point,
keeping every such key and answer. Single disables joining. Always enables
joining without a pause. Joined is the default. Cuts are additional
recording operations in Joined on the traced subset of its comparisons.

| Stream | Calls requested | Direct | Exact | Single | Always | Joined | Hits | Cuts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hops | 130 | 35785 | 35785 | 35785 | 14672 | 20947 | 59 | 5797 |
| Pages | 960 | 266864 | 133432 | 24804 | 22160 | 22160 | 881 | 22160 |
| Transitions | 1200 | 460800 | 460800 | 168960 | 92160 | 168960 | 760 | 38400 |
| Dense | 400 | 153600 | 153600 | 151680 | 92160 | 151680 | 5 | 23424 |
| Rank | 256 | 2049 | 2049 | 2049 | 2049 | 2049 | 0 | 313 |
| Toggle | 256 | 2048 | 16 | 2048 | 2048 | 2048 | 0 | 312 |

* Hops finds the fewest legs by breadth-first search under a cost cap.
  Caps alternate across edge cost boundaries. All keys differ. Seven
  joins unlock 59 hits where a single path with the same pause gets zero.
* Pages greedily wraps words and paginates during a resize and its reverse.
  Joined records 79 calls, tests 1868 guard axes, compares 78 answers and
  completes 62 of 66 attempted joins. It saves 244704 application tests.
  In a model charging just those tests and recording, the extra cost per
  cut must stay below 244704 / 22160 ≈ 11 ordinary tests to beat direct.
  Dispatch and maintenance consume part of that budget.
* Transitions returns every change index for a sensor with separate on/off
  thresholds. Narrowing the upper threshold sweep from 60 to 20 settings
  per row puts Dense near frequent changes. Pauses then skip many useful
  opportunities. Only 1920 tests are saved for 23424 recorded cuts.
* Rank searches distinct keys in permuted order. The pause trims recorded
  cuts from 2049 to 313 but avoids no searches. Alternating just two keys
  in Toggle favors ordinary exact memoization by a wide margin.

The executable also prints actual traced and bypassed calls, guard axes,
integer answer comparisons, boundary checks, non-join axes examined and
successful joins. Each visited axis needs at most two endpoint tests.
The unbounded exact cache is a comparison baseline only.

## Related techniques

This combines familiar ideas from memoization, symbolic execution of
path conditions, trace guards, and interval abstraction. Joining adjacent
equal-output regions resembles combining terms in Boolean minimization.
Here the non-touching axes can have different bounds and are explicitly
intersected. This experiment makes no novelty claim.
