# Two-stage mapping from a single Python file

Copy [speedups_blocks.py](speedups_blocks.py) alongside your application and import `map_stages`. This opt-in experiment has no imports of its own. It needs Python 3.10 or newer and leaves Speedups 0.21.0 untouched.

```python
from speedups_blocks import map_stages

def shelf(row):
    return row.partition("/")[0].upper()

def format_code(label):
    return label[0] + "-" + label[1:].zfill(2)

rows = ("a7/blue", "A7/gray", "b11/black", "a7/blue")
assert map_stages(shelf, format_code, rows) == ("A-07", "A-07", "B-11", "A-07")
```

The first two rows have distinct inputs and share the prepared label `A7`. The last row repeats the first input and can reuse the whole calculation.

## When sharing is safe

Pass a plain tuple and two pure, deterministic callables that return immutable values independent of object identity. On success the result has the values and order of `tuple(map(finish, map(prepare, items)))`. Equal plain integers, strings or bytes of the same exact type can supply an earlier answer. Booleans, subclasses and other objects never serve as lookup keys. The functions must tolerate omitted calls and repeated evaluation. Avoid callbacks that modify state, perform I/O or depend on a fresh object for each row.

The first failing callback stops evaluation. An explicit `StopIteration` from either function raises `RuntimeError` with the original exception as its cause. Other errors propagate. There is no prior training or saved state across calls.

## How this version chooses work

This variant adapts the [BJ candidate](../../benchmarks/accelerator/dual/entries/BJ/candidate.py). It checks arguments even for an empty tuple and calls both functions directly so a callback error cannot look like normal iterator exhaustion. Pairs can share their first answer without building a dictionary.

For larger inputs the function works through at most 4,096 positions at a time. A prefix with repeated values can trigger whole-input reuse within a homogeneous block. A second table can follow a repeated intermediate type across blocks. Each table holds at most 4,096 keys. The output and its assembly still use space proportional to the input length.

A full block probes 129 positions, which can reveal a 128-value cycle. A distinct prefix can hide later repeats. Mixed values, longer cycles, block boundaries and eviction may also lead to extra evaluations. Cheap callbacks, large keys and hash collisions can make direct calculation faster. The earlier BJ timings describe a different implementation and exclude import time.

## Check a trusted copy

Run `python3 -I -B -S -bb check_blocks.py` beside both files. The [standard-library checker](check_blocks.py) exercises direct agreement, exact type handling, mixed labels, collisions, cyclic inputs, table rollover, reentry and recovery after exceptions. It collects no timings.

The SHA-256 of this version of `speedups_blocks.py` is `cf242e357248bce68a64a8cebd9e42dedaafec6cfcafa94e40bf16daf706b82e`.
