# Measurement records with three filters

`cases(seed)` returns three batches. Each contains a name, a tuple of three Boolean predicates and a fresh list of mutable records. A match must pass all three tests. Results keep the original objects in input order, including records with equal values. Each predicate computes its answer from the row alone.

## What the filters measure

**Pump readings.** Each of 20,000 rows holds shaft speed, fluid temperature and two pressure readings. The filters select 1,450–1,550 rpm, at least 65 °C and gauge readings within 2 kPa. The first test is cheap and rejects most rows, leaving little room to improve by reordering.

**Weighing windows.** Each of 5,000 rows contains a target mass and 23 readings in milligrams. The population standard deviation must be at most 6 mg. The mean must be within 8 mg of target, and the first and last four readings must have means within 12 mg of one another. Drift affects both scatter and settling. Computing scatter first saves predicate calls but requires squaring every reading in every window.

**Positioning stage.** The drive switches from X to Y to Z over three consecutive passes of 2,400 windows each. Every window contains 12 displacement samples per axis in micrometers. Each axis must span at most 20 micrometers from minimum to maximum. The model mixes quiet periods with periodic vibration. The other axes receive one quarter of the drive amplitude rounded down. Phase and noise vary independently.

These are synthetic screening rules. At seed 0 the stage predicates have similar rejection counts over the entire batch. Within each pass the difference is pronounced.

| Pass | X rejects | Y rejects | Z rejects |
|---|---|---|---|
| X | 1,786 | 16 | 12 |
| Y | 10 | 1,787 | 7 |
| Z | 6 | 8 | 1,814 |

A window may fail more than one test. A small sample taken from the start can misrepresent the other two passes.

## Reproduce

Use Python 3.10 or newer with the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 0 --time
```

The first command checks every predicate against independent arithmetic, tests inclusive boundaries and compares all six fixed orders by object identity. For seed 0 it finds 525 pump readings, 844 weighing windows and 1,811 stage windows. It reports call counts in order `012`, `021`, `102`, `120`, `201`, `210`, with digits indexing the supplied tuple.

The optional timing uses six rotating rounds of short-circuit list comprehensions. It reports median elapsed time for each fixed order across all three batches together. Record creation and correctness checks are outside those timings.
