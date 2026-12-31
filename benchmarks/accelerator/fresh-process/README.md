# Can the first batch be faster?

A train planner asks whether it is possible to travel between many pairs of stops. Some searches start from the same stop, others end in the same place, and some paths run through the same cycle. The program gets the timetable and the list of questions together. Can it take advantage of shared work before it even has a cache?

This investigation applies that question to graph paths, byte searches, weighted totals and range statistics. See the [measurement plan](PLAN.md) for the decision rule and the [file contract](FORMAT.md) for exact inputs and outputs. The [direct implementations](direct.py) state the operations in Python. The [binary reader and writer](wire.py) give every implementation the same work.

## Try a batch

From this directory, run the following with Python 3.10 or newer. No dependencies are required.

```sh
python3 -IBS -bb check.py
python3 -B -S - <<'PY'
import direct, wire
graph = ((1,), (0, 2), (3,), ())
queries = ((0, 3), (3, 0), (1, 1))
job = wire.encode("reach", graph, queries)
kind, data, requests = wire.decode(job)
answers = direct.SOLVE[kind](data, requests)
print(answers)
assert wire.output(kind, answers) == bytes.fromhex("01 00 01")
PY
```

The first command checks independent answers, exact types, example output bytes, round trips, truncations and extra data. The example prints `(True, False, True)`.

This directory starts with the reference and protocol. Neither establishes a performance result.
