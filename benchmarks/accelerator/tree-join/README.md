# Count matches without building every combination

[Download Speedups Join 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/join-v1.0.0) · [Use Python, SQLite or the command](RELEASE.md) · [Standalone Python module](../../../speedups/joins.py)

Suppose a booking can use several compatible rooms, catering plans and equipment sets. You want a total for each venue. The number of rows describing the options may be tiny compared with the number of possible bookings. This experiment computes the count and the sum of products without writing a record for every booking.

[Study design and method selection](PLAN.md) · [Reference functions](reference.py) · [File reader and writer](wire.py)

[Short report](SUMMARY.md) · [7,550 fresh processes](RESULTS.md) · [5,236 Python calls](FUNCTIONS.md) · [24 reserved generators](new/README.md)

The compiled reduction beat the indexed enumerator by 1.156× and 1.032× across the 72 reserved jobs. The twofold target was missed. On one separate case with 16,777,216 matches, rewriting a SQL query reduced a whole command from 4.79 seconds to 57.54 ms on one pass and 4.64 seconds to 40.26 ms on the next. The [frozen rules](PLAN.md) separate those examples from the application results.

In memory, the Python reduction beat a partial join on all 72 reserved jobs in both passes, with aggregate ratios of 12.52× and 11.84×. The 24 specialists were faster overall on the familiar jobs. The two experiments answer different questions.

## Contract

There are 1 to 12 tables, each containing up to 32,768 rows. A row is a signed 32-bit weight and three signed 32-bit fields. Keep duplicate rows. Each table after table zero has exactly one earlier parent. Edge `(parent, a, b)` for table c requires its parent's field a to equal field b of the row in c. Field numbers run from 1 to 3. A separate field of the root row determines the group. An empty table makes the whole join empty.

Select one row per table and keep selections satisfying every edge. Count each selection once and multiply all its weights. Return one record per group with a match, in ascending key order, giving the key, the number of selections and the sum of these products. Zero and negative weights are valid. A zero weighted sum never erases a positive count. The Python functions use arbitrary precision. SQL comparisons require signed 64-bit exact arithmetic throughout.

The compiled implementation checks a conservative bound before running. In each table add the larger of 1 and the absolute weight for each row. Replace an empty total by 1. Multiply these totals across the tables and require the result to be at most 2¹²⁰. This bounds both counts and sums of absolute weight products, including partial results on any subset of tables. Files beyond the bound may still have small final answers.

## A small example

```python
from reference import oracle

rooms = ((2, 7, 0, 4), (3, 8, 0, 4))
meals = ((3, 7, 0, 0), (-3, 7, 0, 0))
kits = ((2, 7, 0, 0), (4, 7, 0, 0))
items = ((rooms, meals, kits), ((0, 1, 1), (0, 1, 1)), 3)
answer, peak = oracle(*items)
assert answer == ((4, 4, 0),)
```

Room 8 has no compatible meal. The other room yields two meal choices and two equipment choices. The four selections have a total of zero because their signs cancel. Once the root row is fixed, the choices in its child branches are independent. Multiply the two counts and separately multiply the two sums by the root weight. Adding these pairs for rows with the same key gives the next table's summary. Repeating from the leaves to the root yields the requested answer. This reasoning assumes a tree of equalities and the stated two aggregates.

## Build and check

Use Python 3.10 or later with a recent SQLite and Rust with edition 2021 support and `split_at_checked`. Work in this directory with trusted test files.

```sh
out=$(mktemp -d)
python3 -IBS -bb check.py --extra
rustc --edition=2021 --test -C overflow-checks=yes native/main.rs -o "$out/tests"
"$out/tests" --test-threads=1
rustc --edition=2021 -C opt-level=3 -C strip=symbols -C overflow-checks=yes native/main.rs -o "$out/join"
python3 -IBS -bb fixtures.py "$out/join"
```

The exhaustive check covers 642 small cases, including the [targeted challenges](challenges), on 12 Python functions and four SQL statements. Another 33 constructed joins check large exact answers in the compiled implementations, including 2⁸⁴ selections. The native comparison also covers 96 complete examples from 24 [application generators](applications). The enumerator checks cases with at most two million matches in this test. The larger answers are checked without expanding the join.

## File format

All integers are little endian. Start with ASCII `JT01`, a one-byte table count and a one-byte grouping field number. Write each edge in child order as three unsigned bytes for the zero-based parent index and the two field numbers. For each table in order write its unsigned 32-bit row count and its rows, each four signed 32-bit integers. No padding or trailing data. Output is a sequence of 36-byte records, each a signed 32-bit key, unsigned 128-bit count and signed 128-bit total. An empty output means no matches on success. Check the process exit code first.

```sh
python3 -IBS -c 'import sys; sys.path.insert(0,"."); import wire; open(sys.argv[1],"wb").write(wire.pack((((2,7,0,4),),((3,7,0,0),)),((0,1,1),),3))' "$out/job.jt"
"$out/join" CR "$out/job.jt" > "$out/result"
python3 -IBS -c 'import sys; sys.path.insert(0,"."); import wire; print(wire.decode(open(sys.argv[1],"rb").read()))' "$out/result"
```

The answer is `((4, 1, 6),)`. The command accepts the eight [method identifiers](native/engines.rs). Use the separate `ENUM` control only on small known result counts. It explicitly walks every matching combination.

## Verify the records

Run the following in this directory. The extra input check regenerates every confirmation file and independently computes each answer. The ordinary verification checks the reserved manifest, schedules, timings, checksums and generated tables without running the timed programs. Neither check establishes the state of the machine at measurement time.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
python3 -IBS -bb in_memory.py check
python3 -IBS -bb in_memory.py verify
```

To repeat the measurements, follow the [whole-command instructions](new/README.md). To time the Python functions use these commands with a fresh output directory. Each pass also tests each method’s answer against the independent oracle.

```sh
python3.13 -IBS -bb in_memory.py run 1 "$out/memory-1.jsonl"
python3.15 -IBS -bb in_memory.py run 2 "$out/memory-2.jsonl"
```
