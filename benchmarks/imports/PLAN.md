# Fresh-process cost of importing speedups

The comparison asks how long a new Python process takes to produce a checked
reply and exit. **Current** uses the package from this checkout. **Eager**
uses the same files with one substitution. Its `speedups/__init__.py` is
the byte-for-byte copy in [eager.py](eager.py), captured before deferred
imports. The reference digest is pinned in [trial.py](trial.py). Keep both
benchmark files unchanged when testing a new initializer.

## Run from the repository root

Use Python 3.10 or later with the standard library. Keep raw observations
outside the checkout. A smoke run exercises all checks with one measured
block per case. Its timings are unsuitable for performance claims.

```sh
python3 -B benchmarks/imports/trial.py --quick
```

For a full comparison, run the two interpreters separately on one quiet
machine without changing the checkout. The parent uses its own Python
executable to start every child.

```sh
mkdir -p ../import-records
python3.13 -B benchmarks/imports/trial.py --out ../import-records/py313.json
python3.15 -B benchmarks/imports/trial.py --out ../import-records/py315.json
python3 -B benchmarks/imports/trial.py --verify ../import-records/py313.json
python3 -B benchmarks/imports/trial.py --verify ../import-records/py315.json
python3 -B benchmarks/imports/trial.py --report ../import-records/py313.json ../import-records/py315.json
```

`--verify` also checks package source hashes against this checkout. The
offline `--report` command needs only the two records and the matching
`trial.py` and `eager.py`. It prints Markdown in numeric version order.
It requires matching package sources, run mode, implementation, platform and
architecture, with different Python minor versions. Neither command
launches workers. Compare initializers within each runtime.

## What runs in a child

| Case | Complete task |
|---|---|
| plain | Return the same string as the import case without loading speedups |
| import | Import the package and return its name without requesting an export |
| fixed | Construct `FixedRows` and use checked `encode` for one full LF-terminated JSON document |
| graph | Compile an order total with `Graph` and return the original and edited totals and subtotals |
| adaptive | Run a short `AdaptiveMap` batch with repeated arguments |
| flight | Run an event loop, await `SingleFlight.get_many`, return the ordered values and counts, and close the pool |
| race | Import the race submodule first, call the package-level function and check the winner, value and exact work counts |
| all | Use `from speedups import *` and verify every public binding against its defining module |

The public name order and defining modules come from the preserved source.
Package workers check the selected source path. All workers compare types recursively,
including nested tuples and lists. It writes the full document bytes for
`fixed` and a deterministic ASCII representation with a newline otherwise.
An unexpected exit, diagnostic or byte mismatch aborts the run. This checks
both implementations against expected answers even if they share a bug.

## Timing and order

Before timing, the driver stages matching Python and C sources in two empty
sibling directories and verifies the copies. No distribution build, native
compilation or installation is needed. Each launch runs a single case with
`-I -S -B`, inserts only its selected package root ahead of the standard
library and starts with no speedups module loaded. The copies contain no
package bytecode. Interpreter startup excludes site customization. The OS
file cache and standard library bytecode can be warm.

The parent measures wall time with `perf_counter_ns` around a blocking
subprocess call. Launch, interpreter startup, worker compilation, imports,
application work, child checks, full output capture and shutdown all count.
Staging, parent verification and reporting are outside the interval.
The plain case shows startup variability. Its cost is never subtracted.

For each case one warmup block is followed by 12 measured blocks of four
launches. Each block uses eager/current/current/eager or the reverse.
The outside arm alternates per case and the starting case rotates. This
gives 24 measured launches per arm per case, with 384 measured launches
overall. No samples are discarded beyond the declared warmups.

Time columns are medians of individual launches. Within each block, average
the two launches per arm. Report the median eager/current ratio and median
eager minus current time over those paired means. A ratio below one favors
eager. MAD is the median absolute deviation of the paired time savings.
A win means the current mean was strictly lower in that block.

## Evidence and limits

Each JSON row records block number (`-1` for warmup), case, position from
zero, arm, elapsed nanoseconds and SHA-256 of the actual reply. The record
also contains runtime metadata, flags, source and worker hashes, expected
replies and a checksum of the canonical JSON excluding the checksum field.
The checks detect corruption and schedule errors. They do not authenticate
the machine or prove that reported timings are genuine.

These measurements cover short-lived programs from source. They do not
predict steady-state costs in an existing interpreter, imports from a
bytecode-populated installation or cold storage latency. Deferring imports
may transfer work to first use. The cases that need asyncio or the entire
public API expose that cost.
