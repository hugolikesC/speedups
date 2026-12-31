# Four batch operations in one executable

Each number selects a different algorithm for the operation in the file. Number 0 is the direct control. Number 1 is a grouped or indexed control. Numbers 2 through 5 are alternatives. The [dispatcher](engines.rs) sends every algorithm the same decoded input. The [binary contract](../FORMAT.md) specifies all answers, including empty and repeated queries.

| Operation and results | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| [rect](../dev/native-rect.md) | [BW](rect/BW/README.md) | [CO](rect/CO/README.md) | [R](rect/R/README.md) | [AM](rect/AM/README.md) | [BD](rect/BD/README.md) | [BP](rect/BP/README.md) |
| [text](../dev/native-text.md) | [BY](text/BY/README.md) | [CR](text/CR/README.md) | [V](text/V/README.md) | [AN](text/AN/README.md) | [BH](text/BH/README.md) | [BQ](text/BQ/README.md) |
| [reach](../dev/native-reach.md) | [BT](reach/BT/README.md) | [CI](reach/CI/README.md) | [D](reach/D/README.md) | [AA](reach/AA/README.md) | [AS](reach/AS/README.md) | [BJ](reach/BJ/README.md) |
| [span](../dev/native-span.md) | [BU](span/BU/README.md) | [CJ](span/CJ/README.md) | [G](span/G/README.md) | [AE](span/AE/README.md) | [AY](span/AY/README.md) | [BO](span/BO/README.md) |

## Build and run

Use stable Rust with edition 2021 and Python 3.10 or later from this directory. No packages beyond the standard libraries are required. The original build used rustc 1.100.1 on an Apple Silicon Mac. Choose a new output directory to keep artifacts outside the project.

```sh
out=$(mktemp -d)
rustc --edition=2021 -C opt-level=3 -C overflow-checks=yes -C strip=symbols main.rs -o "$out/batch"
rustc --edition=2021 --test -C debuginfo=0 -C overflow-checks=yes main.rs -o "$out/tests"
"$out/tests" --test-threads=1
rustc --edition=2021 -C opt-level=2 -C overflow-checks=yes validator.rs -o "$out/check"
cd ..
python3 -IBS -bb challenge.py "$out/check"
python3 -B -S - "$out" <<'PY'
import pathlib, sys, wire
example = wire.encode("text", b"banana", ((0,6,b"ana"), (1,4,b"na")))
(pathlib.Path(sys.argv[1]) / "example.sb").write_bytes(example)
PY
"$out/batch" 2 "$out/example.sb" | od -An -tx1
```

The two answers are 2 and 1. Expect `02 00 00 00 01 00 00 00`. The first search counts both occurrences, where the two copies share the letter a.

## Development measurements

The [driver](../develop.py) created a new process and collected every output byte for every invocation. All 24 applications had 3,072 requests. Graphs had 6,144 vertices. Other data had 32,768 items. The four operations ran in the order reach, rect, span, text. Each file saw five shuffled repetitions of the six alternatives. These 720 launches used a larger workload than the Python comparison. Comparing the two sets of times directly would confound language, algorithm and job size.

| Operation | Direct total, ms | Best fixed alternative, ms | Method | Ratio |
| --- | ---: | ---: | ---: | ---: |
| [Path](../dev/native-reach.md) | 73.30 | 57.21 | 2 | 1.281× |
| [Filtered totals](../dev/native-rect.md) | 157.95 | 61.25 | 2 | 2.579× |
| [Range statistics](../dev/native-span.md) | 70.07 | 48.30 | 4 | 1.451× |
| [Text](../dev/native-text.md) | 163.73 | 60.99 | 2 | 2.685× |

The unit is the sum of six job medians. The winner was selected separately for each operation after timing. For example, on text the sum for method 1 was 61.83 ms, only slightly higher than the winning 60.99 ms. Direct scanning is often a weak comparison. The development evidence falls short of the broad target.

The tests used the same executable for all comparisons with overflow checks enabled. Parent runtime, process creation, file reading, algorithm work and full output collection all influence elapsed time. Python created the process with a working directory and a timeout, and other project work was active. New runs will produce different times.

Recreate the tables from the four stored records or run new measurements from the parent directory.

```sh
python3 -IBS review.py dev/native-*.json
for family in reach rect span text
do
  n=32768
  if [ "$family" = reach ]; then n=6144; fi
  python3 -IBS develop.py "$out/$family.json" --binary "$out/batch" --kind "$family" --n "$n" --q 3072 --runs 5
done
```
