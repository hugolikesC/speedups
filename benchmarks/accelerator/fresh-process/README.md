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

## What happened with 1,200 filtered totals?

Of six approaches, the [sweep by position](algorithms/rect/AA/README.md) had the best development median on the synthetic voltage records. It took 57.45 ms for an entire process. Scanning each range individually took 636.79 ms. On a bus timetable, direct scanning beat all six alternatives. Choosing just one of the six across these jobs gave a 3.757× ratio of sums for [CI](algorithms/rect/CI/README.md) against scanning. Several other indexed methods came close.

[Every development launch](dev/python-rect.json) · [All six comparisons](dev/python-rect.md) · [Decisions and limits](PLAN.md)

These results guided further work. We picked the best methods after measurement and tested on one machine while other work was active. They cannot predict how much a preselected method will save on a new distribution.

## Six algorithms per family

Each link leads to an explanation beside a standalone implementation and its own tests. The [common checks](differential.py) exercise all 24 against identical input for each family, including degenerate windows and graph cycles.

| Family | Methods |
| --- | --- |
| rect | [D](algorithms/rect/D/README.md) · [AA](algorithms/rect/AA/README.md) · [AS](algorithms/rect/AS/README.md) · [BJ](algorithms/rect/BJ/README.md) · [BT](algorithms/rect/BT/README.md) · [CI](algorithms/rect/CI/README.md) |
| text | [G](algorithms/text/G/README.md) · [AE](algorithms/text/AE/README.md) · [AY](algorithms/text/AY/README.md) · [BO](algorithms/text/BO/README.md) · [BU](algorithms/text/BU/README.md) · [CJ](algorithms/text/CJ/README.md) |
| reach | [R](algorithms/reach/R/README.md) · [AM](algorithms/reach/AM/README.md) · [BD](algorithms/reach/BD/README.md) · [BP](algorithms/reach/BP/README.md) · [BW](algorithms/reach/BW/README.md) · [CO](algorithms/reach/CO/README.md) |
| span | [V](algorithms/span/V/README.md) · [AN](algorithms/span/AN/README.md) · [BH](algorithms/span/BH/README.md) · [BQ](algorithms/span/BQ/README.md) · [BY](algorithms/span/BY/README.md) · [CR](algorithms/span/CR/README.md) |

Run these checks and recreate the table from this directory.

```sh
python3 -IBS -bb differential.py --small 320
python3 -IBS review.py dev/python-rect.json
```

To take a fresh measurement use a new destination. The input seed, child order and first execution of each child are included in the [driver](develop.py). A new file will contain new times.

```sh
python3 -IBS develop.py new-rect.json --kind rect --n 12288 --q 1200 --runs 3
```

The Rust [decoder](native/codec.rs) implements the same byte format independently. Compile its tests with `rustc --edition 2021 --test native/codec.rs -o codec-test`, then run `./codec-test`.
