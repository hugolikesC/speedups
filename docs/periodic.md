# Repeated updates without a saved simulation

A process uses the same sequence of steps repeatedly and only the final counters matter. With integer addition and multiplication by fixed coefficients, `Accelerator.advance` can combine many steps and calculate the final tuple in one call. The method constructs what it needs on this input. It keeps no fitted plan or history for the next call.

## Count stock and cumulative exposure

A pallet starts with ten boxes. Alternating shifts add three and remove one. At the end of each shift record the new stock level and add that value to a running sum. Two shifts produce levels thirteen and twelve, so their total exposure is 25 box-shifts.

```python
from speedups.accelerator import Accelerator

initial = (10, 0)
receive = ((1, 0, 3), (1, 1, 3))
dispatch = ((1, 0, -1), (1, 1, -1))
schedule = (receive, dispatch)

engine = Accelerator()
assert engine.advance(initial, schedule, 0) == (10, 0)
assert engine.advance(initial, schedule, 2) == (12, 25)
assert engine.advance(initial, schedule, 3) == (15, 40)

pairs = 10**12
assert engine.advance(initial, schedule, 2*pairs) == (
    10 + 2*pairs,
    2*pairs*pairs + 23*pairs,
)
```

The two rows in a step read the same old state. To calculate the second field on the receiving shift, add the old stock, the old running sum and three. The update uses the coefficient 1 for each field and the constant 3. A row of only zero coefficients sets a field to its constant. Reordering the steps can change the answer.

## Interface

* `state` is a tuple of one to 16 plain Python integers.
* `schedule` is a tuple of one to 16 steps, repeated in order from the beginning. A step is a tuple with one row per state field. Each row has one coefficient per old field followed by a constant. Rows are tuples.
* Starting values, coefficients and constants must all be in the inclusive range from −1,000,000 to 1,000,000. Booleans, floats and custom numeric objects are rejected.
* `ticks` counts individual steps, from zero through 10¹⁵. An incomplete last period uses just the corresponding prefix. The result is an integer tuple of the same length as the initial state.

For a standalone function, import `advance` from `speedups.periodic`. Both automatic and reuse strategies use the same solver without retaining input data. With `strategy="direct"` the accelerator uses independent dense matrix powers. With `verify=True` the normal strategy runs both calculations and compares results, which costs extra time.

## Limits

Use this for bounded-growth inputs. A result longer than 4,096 bits in any field, or an oversized power or state at a checked step of the calculation, raises `OverflowError`. This is a limit on the chosen evaluation method. The dense reference can reach the limit even when a shortcut finds a small final answer, for example when an unstable transformation fixes the initial state. The method does not track or enforce a size constraint on every physical step that it skips.

If a rule rounds numbers, enforces a conditional cap or depends on an external event, these fixed rows may give a different process. If every intermediate state is required, the final tuple alone cannot supply it. For very short sequences a direct update can be faster because no new representation is needed.

The [research comparison](../benchmarks/accelerator/periodic/RESULTS.md) studies preparsed inputs. The [selected algorithm](../benchmarks/accelerator/periodic/CHOICES.md) also uses exact vector differences. The public interface adds type, shape and growth checks. Its total cost can differ from the research timing.

## What a new process costs

In a [fresh command comparison](../benchmarks/accelerator/periodic/LAUNCH.md) the installed method beat every one of 24 direct loops at both 200,000 and two million steps in two passes. At two million steps the loops took 4.86× and 4.18× as long in total. At twelve steps most loops finished first. The dense matrix comparison stayed close over the full process lifetime. Each timer included Python startup, imports, reading a prepared file, public checks and exit. Installation and input preparation were separate. All measurements used one Apple Silicon Mac.
