# Auditing incremental evaluation

Run `python3 -B check.py` with Python 3.10 or newer. The self-test accepts four
correct implementations and checks why each of 34 deliberate faults fails.
All inputs are generated locally. Only the standard library is needed.

To check a function `run(evaluate, initial, frames)`, put `probe.py` on the
import path and call

```python
from probe import audit

report = audit(run)
```

The result is a JSON-compatible dictionary of counts. A mismatch raises an
exception. Ten streams contain 2,091 frames, 194 empty request lists and
7,197 requests. Evaluation and read counts depend on the implementation.

Each input frame pairs a mutable dictionary of changes with a list of request
IDs. A separate state applies the entire edit on consumption, treating
`None` as deletion. The probe checks each read, even one whose answer is
ignored, and computes the expected results directly from that state. Results
must match in order, value and exact type. A runner may prime one frame,
skip redundant work, or repeat and reorder calls on current IDs.

One route switches between two keys that both hold 7. A later edit to the
new key arrives without requests. A stale dependency then gives 7 instead of
8. Other cases cover missing keys, reversals, repeated reads and IDs, and
the difference between `True` and `1`. A 2,053-frame journal revisits a
dormant request after a silent update. The last stream changes the evaluator
while keeping the preceding state and request IDs.

The probe guards against reading ahead and retains input snapshots and
output lists. It compares earlier lists at every yield within a stream,
then rechecks all types and values at exhaustion and across runs. This
deliberately quadratic retention check belongs outside timed measurements.
Finite tests cannot rule out hidden state, every transient mutation or
unobserved behavior. Run only trusted code.
