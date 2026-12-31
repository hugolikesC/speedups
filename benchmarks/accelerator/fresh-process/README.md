# Can the first batch be faster?

[Download Speedups Batch 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/batch-v1.0.0) · [Using the command and Python helper](RELEASE.md) · [Build and test](DECISION.md)

A train planner asks whether it is possible to travel between many pairs of stops. Some searches start from the same stop, others end in the same place, and some paths run through the same cycle. The program gets the timetable and the list of questions together. Can it take advantage of shared work before it even has a cache?

This investigation applies that question to graph paths, byte searches, weighted totals and range statistics. See the [measurement plan](PLAN.md) for the decision rule and the [file contract](FORMAT.md) for exact inputs and outputs. The [direct implementations](direct.py) state the operations in Python. The [binary reader and writer](wire.py) give every implementation the same work.

## Confirmation on 144 distinct files

[Short report](SUMMARY.md) · [All 12,960 launches](RESULTS.md) · [Selection rules](DECISION.md) · [New generators](new/README.md)

The automatic command beat both Python comparators on all 144 job medians in two passes. Against the stronger Python program the ratios of summed medians were 5.52× and 4.99×. Against the direct compiled control they were 1.36× and 1.33×. Compiled method 5 took less time in total than automatic selection in both passes. The twofold target across all four families was missed.

Check the arithmetic, schedules, answer fingerprints across passes and tables with the first command. The second regenerates each input and computes every reference answer again. Neither command collects new timings.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
```

The records include both runtime versions, build fingerprints, method order and complete timings. The verifier checks internal consistency. It cannot recover machine state or attest that clocks and result labels were recorded faithfully. See [the protocol](DECISION.md) to measure locally.

## Does it work on real documents?

We ran the unchanged executable on 24 questions about a particular snapshot of this repository, then on 24 stress tests. The questions are synthetic, the documents are real and the clock starts once an input file is ready. In the two passes the automatic command was 5.48× and 4.95× as fast as the stronger Python method on the document jobs. Its comparison with a direct compiled method changed direction across passes. See the [individual medians and all 4,320 launches](TRANSFER.md). The result does not measure reading a vault or starting an editor.

The first check runs without Git. The second additionally needs the [pinned tree](https://github.com/hugolikesC/speedups/tree/d29225ad86235f56f2bc1db361702325cbd80742) in the local Git history. It rebuilds each input and answer, then compares their fingerprints with both passes.

```sh
python3 -IBS -bb external.py verify
python3 -IBS -bb external.py verify --inputs
```

To repeat the experiment, use the [original build instructions](DECISION.md) and the matching executable and timer. This runner checks the two binary fingerprints before launching. A different build needs a separate experiment. Choose new paths for the output files.

```sh
python3.13 -IBS -bb external.py run 1 "$out/batch" "$out/clock" "$out/one-extra.jsonl"
python3.15 -IBS -bb external.py run 2 "$out/batch" "$out/clock" "$out/two-extra.jsonl"
```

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

## Development results from 720 compiled launches

[Build the command and compare six methods per operation](native/README.md). The Rust command uses the same reader, writer and compiler flags for every method. A five-run comparison used 3,072 requests per job. Relative to direct evaluation, the fastest fixed alternatives by family gave ratios from 1.281× to 2.685×. An indexed control was often much closer. These are separate, larger inputs than the Python jobs.

The [test harness](challenge.py) sent the compiled implementations 1,856 complete batches containing 234,462 answers. It included [288 independent challenges](challenges/) and maximum-size examples. Some inputs repeat. There were 1,661 distinct byte streams. All six implementations of each operation produced identical expected bytes on these fixtures. The individual module tests also passed, 121 in total.

## Development results from 504 launches

Each application contributed one synthetic batch of 1,200 requests. Each process answered the entire batch, including input and output. Each family has six applications, one direct method and six alternatives. Three launches per cell gave 504 launches. The [audit](review.py) reconstructs input and answer fingerprints, execution order and every table from the records.

| Family | Direct total | Best fixed alternative | Its total | Ratio | Times direct beat all six |
| --- | ---: | --- | ---: | ---: | ---: |
| [Weighted filters](dev/python-rect.md) | 1,081.04 ms | [CI](algorithms/rect/CI/README.md) | 287.70 ms | 3.757× | 1 |
| [Byte searches](dev/python-text.md) | 331.40 ms | [AE](algorithms/text/AE/README.md) | 242.80 ms | 1.365× | 1 |
| [Directed paths](dev/python-reach.md) | 321.10 ms | [BW](algorithms/reach/BW/README.md) | 265.08 ms | 1.211× | 2 |
| [Range statistics](dev/python-span.md) | 447.32 ms | [CR](algorithms/span/CR/README.md) | 237.38 ms | 1.884× | 0 |

Totals sum six medians. The selection uses these measurements, so it needs a fresh test. The machine ran CPython 3.13 on Apple Silicon. Review input creation, selection and timing separately in [the source](develop.py). Other project work was active during development. Python process startup and runtime overhead were substantial. Only one family cleared 2× against scanning. Four jobs were faster with direct evaluation than with any competing algorithm.

Use the following commands to check the 24 generators and all the development tables. Each application has a description and its own checks in the [applications folder](applications/).

```sh
python3 -IBS -bb differential.py --applications --small 320
python3 -IBS review.py dev/python-*.json
```

The same tests on CPython 3.10, 3.13 and 3.15 checked 582,666 primary answers per interpreter plus extra reversed and empty batches. This checks finite samples. It cannot prove an algorithm correct for every input.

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
