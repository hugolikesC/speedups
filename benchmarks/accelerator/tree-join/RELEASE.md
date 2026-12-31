# Speedups Join 1.0.0

Count matching row selections and sum their weight products, grouped by a root label. Use the self-contained Python module on Python 3.10 or newer, run a generated SQLite statement, or run the included Apple Silicon command. No training, saved plan or background service is needed.

This release handles a tree of integer equality conditions. Use it when you want grouped totals and can avoid listing every combination. It cannot return each matching row, handle arbitrary SQL, or promise that a small job will run faster.

## Start here

Check the archive against the release SHA256SUMS before extraction. In the extracted folder verify the files, then run the Python and SQLite examples.

```sh
shasum -a 256 -c CHECKSUMS.txt
python3 -IBS -bb examples.py
```

The macOS executable is an arm64 build for Apple Silicon targeting macOS 11.0 or newer. It has an ad hoc linker signature and no Apple notarization. The Python module can be used on its own. To test the command on a compatible machine, run these in the same folder.

```sh
codesign --verify --strict ./speedups-join
python3 -IBS -bb examples.py ./speedups-join
./speedups-join CR examples/many.jt > many.out
cmp many.out examples/many.out
```

## Use ordinary Python tuples

Copy `joins.py` next to your program. From a checkout use `from speedups.joins import join_totals`. Each table is a tuple of rows. A row holds a signed integer weight and three integer fields. Retain repeated rows. An edge `(parent, a, b)` compares field a in an earlier table with field b in the next table. The first edge describes table 1. The root is table 0.

```python
from joins import join_totals, join_sql

venue = ((2, 7, 0, 4),)
meals = ((3, 7, 0, 0), (-3, 7, 0, 0))
kits = ((2, 7, 0, 0), (4, 7, 0, 0))
edges = ((0, 1, 1), (0, 1, 1))
tables = (venue, meals, kits)
assert join_totals(tables, edges, 3) == ((4, 4, 0),)
print(join_sql(edges, 3))
```

Field 3 of the venue gives label 4. There are four choices and their signed totals cancel. Results are sorted by signed label. Every group with at least one match appears, including a zero total. The checked function accepts 1 to 12 tuple tables, up to 32,768 rows per table and four plain signed 32-bit integers per row. Counts and totals use arbitrary precision. Only use `check=False` on tuples already known to satisfy the entire input contract. That skips a validation pass. The published function timings used the underlying reduction on validated rows and excluded the public wrapper.

## Use an existing SQLite database

Give the inputs names `t0`, `t1`, and so on, with columns `w, k1, k2, k3`, using temporary views if convenient. Use only non-null integers with all intermediate products and sums in signed 64-bit range. The text generator does not read the database and cannot verify those bounds. Use Python when in doubt.

```python
rows = tuple(connection.execute(join_sql(edges, 3)))
```

Every example includes a ready-to-read SQL file. SQLite chooses the physical plan. Existing indexes, group sizes and data distributions can change performance. The published SQL comparison started with an input file and included a new database and inserts.

## Use a file once

```python
from pathlib import Path
from subprocess import run
from joins import pack_join, unpack_totals

Path("booking.jt").write_bytes(pack_join(tables, edges, 3))
reply = run(["./speedups-join", "CR", "booking.jt"], check=True, capture_output=True)
print(unpack_totals(reply.stdout))
```

Use the command directly for files that are already encoded. Converting Python objects and starting a second process can take longer than using the Python function. The native reader bounds its arithmetic by multiplying each table's sum of absolute weights with zero weights replaced by one and empty tables contributing one. The bound must not exceed 2¹²⁰. Use the Python function for larger exact totals.

The `CR` method is the selected compiled reduction. The additional `ENUM` research control explicitly visits every match. Use it only for small, known match counts. All input files should be trusted.

## Build from source

The measured build used rustc 1.100.1 and the output name `join-dev`. That filename becomes the identifier in the linker's signature. The distributed file is the same measured binary renamed to `speedups-join`. The byte comparison below is for the same toolchain and target. Different compilers, platforms and output names can produce different bytes.

```sh
rustc --edition=2021 -C opt-level=3 -C strip=symbols -C overflow-checks=yes native/main.rs -o join-dev
python3 -IBS -bb examples.py ./join-dev
cmp ./join-dev ./speedups-join
```

See the [field guide and file format](https://github.com/hugolikesC/speedups/tree/d92b295ea111ce62746e38b32efddb9553cf04f8/benchmarks/accelerator/tree-join) for tests, controls, individual timings and losses. On the controlled 257-row example, early grouping made the SQL command 83.3× and 115.2× as fast as direct SQL on two passes. On the 72 reserved jobs the SQL totals were close. The compiled method was 1.156× and 1.032× as fast as indexed enumeration on those jobs. These figures come from one Mac and depend on the exact comparison.
