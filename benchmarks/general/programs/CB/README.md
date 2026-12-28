# Jump over repeated actions

Run `python3 -B check.py` here with Python 3.10 or later. The check compares
full replies, exercises run boundaries and reports transition counts.

Each input is `(operation, initial_state, runs)`. A run `(action, n)`
represents n consecutive applications of the same action, with n a
nonnegative integer. State carries across runs. Each implementation returns
`(final_state, integer_total, ordered_bytes)` with the total starting at zero.

## Jobs

* **Tank simulation.** State is depth and pump speed. At depth 20 or
  higher, raise speed by one. At 8 or lower, reduce it by one. Clamp speed
  to 0–7 and emit each changed speed. Add the run's inflow and subtract
  speed each tick, flooring depth at zero. Sum squared speeds.
* **Printing.** For each 4-bit gray level, add the rounded correction
  `(3 * last_error + older_error + 2) // 4`. At 8 or higher emit 255
  and subtract 15 from the corrected level. Otherwise emit zero.
  Shift the residual into the two-error state and count lit dots.
* **Dispatch.** Add three positive weights to three worker credits, select
  the highest credit with ties favoring the lowest index, then debit that
  worker by the weight sum. Emit its index. The fourth state field holds
  the previous worker, with −1 meaning none. Count changes after the first job.

For example, equal weights generate 33 full rotations and two more jobs.

```python
from trial import direct, strong, optimized

job = ("dispatch", (0, 0, 0, -1), (((1, 1, 1), 101),))
expected = ((-1, -1, 2, 1), 100, bytes((0, 1, 2)) * 33 + bytes((0, 1)))
assert direct(job) == strong(job) == optimized(job) == expected
```

## Three implementations

`direct` applies the transition once per action. `strong` uses specialized
loops with scalar locals, direct byte appends, a precomputed dispatch debit
and a built-in byte count for printing.

`optimized` uses the same `jump` routine throughout. Runs shorter than 96
use the specialized loop. Otherwise, index the initial state and up to
`min(64, n // 12)` transitions by exact state, recording the running total
and output length at each step. On a miss, run the specialized loop on
the unprocessed suffix.

If step i returns to the state after step j, the i − j transitions after
checkpoint j form a repeatable period. Divide the remaining count by that
length. Multiply the observed total difference by the quotient and replay
the period's byte sequence that many times. For remainder r, the entry
at j + r gives the final state, residual total relative to j and exact
byte cutoff, including silent steps.

## Limits

States must be immutable and hashable. All feedback belongs in state.
The tally and output cannot influence subsequent transitions. Each step
emits at most one byte. With fixed-size states and arithmetic, a run
costs O(1 + executed transitions + output bytes), with at most 65 state
records and a 4096-byte replay tile. Final conversion copies the entire
output. Raw actions would also need a grouping pass.

The adverse dispatch case uses weights a, a + 1 and b. To repeat credits
after p steps, the weight sum must divide both p × a and p × (a + 1),
hence p itself. The sum exceeds each run length. No jump is possible,
and discovery adds work to the specialized loop.
