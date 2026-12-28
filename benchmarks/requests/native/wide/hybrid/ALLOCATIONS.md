# Allocation plan for five native query engines

Compare Hybrid, D, E, B and Masked using CPython's `tracemalloc`. The
primary comparison is **current traced bytes after dropping the first
complete reply**. Report the median and observed range separately for
each method and case. Other checkpoints and cumulative peaks are
diagnostics. There is no speed, memory or win threshold.

## Reproduce

Run from this directory with regular GIL-enabled CPython 3.10 or newer
on macOS or Linux. Collection needs development headers, a local C11
compiler and a temporary filesystem supporting hard links. Build and
load only trusted sources. Use a separate new JSON file per run.

```sh
python3 -I -B -S -bb allocations.py --quick --out smoke.json
python3 -I -B -S -bb allocations.py --quick --verify smoke.json
python3 -I -B -S -bb allocations.py --out allocations.json
python3 -I -B -S -bb allocations.py --verify allocations.json
python3 -I -B -S -bb allocations.py --report allocations.json
```

Verification and reporting read the saved JSON and source files offline.
They never build or load the measured extensions. They require this exact
driver, plan, five C files and build helper. They reconstruct the methods,
case and repetition order, all root and answer hashes and expected activity,
check binary hash consistency and check byte fields and cumulative peaks.
The record checksum detects accidental changes. It cannot certify the
origin of a file or prove that reported observations actually occurred.

## Fixed cases

Every case has 65,536 possible question IDs and 16,384 integer inputs.
Input i starts at 1,000,000 + i. The only edit replaces input zero by
5,000,000. Each case requests the same ordered roots before and after.

| Case | Roots | Questions reached | First input reads | Changed replies |
|---|---:|---:|---:|---:|
| sparse | 32 | 128 | 128 | 1 |
| partial | 2,048 | 8,192 | 8,192 | 2 |
| dense | 16,384 | 65,536 | 65,536 | 4 |
| kits | 4,096 | 4,097 | 61,441 | 4,096 |

Use the [earlier chain topology](../resident/PLAN.md) for the first three
cases. Divide question IDs into four layers of L equal lanes. For R roots,
take s = L // R and lane k = i × s + i % s for each i in 0 through R − 1.
Request 3L + k. At level j in 0 through 3, the question reads input
(37k + 17j) % 16384. It returns that integer at level zero, otherwise the
larger of that input and the preceding level's answer on the same lane.

The separate kit-pricing diagnostic uses the same root selection. Each
quote adds one shared assembly fee from question zero to 15 component
prices. Question zero reads input zero. Each category j in 1 through 15
has 1,024 prices. A ten-bit window on the kit number k selects its price
at input `1024*j + ((k >> ((j-1) % 5)) & 1023)`. All kits depend on that
single fee. Unlike the chains, this synthetic case creates new integers
and puts pressure on storage for many direct dependencies.

The quick mode runs one rotation with 4,096 possible questions and
32, 128, 1,024 and 256 roots respectively. Inputs stay at 16,384.
Keep these plumbing checks separate from the full matrix.

## Collection and checks

Compile each pinned source once with the same release helper. Run five
rounds in table order, one fresh isolated process per observation, 100
in total. Rotate the method list left by the sum of the zero-based round
and case indices modulo five. Each method visits each position once
per case. No additional engine references survive between observations.

Load the extension and preflight a separate one-question engine. Prepare
the inputs, ordered requests, expected replies, counters and sampling
buffers before tracing. Disable automatic cyclic collection and collect
once. Start a one-frame trace immediately before construction. Record
current bytes and the cumulative peak after each step.

1. Construct the engine.
2. Populate it and drop the first reply.
3. Request the same roots unchanged.
4. Apply the single edit with no requested roots.
5. Request the roots again.
6. Clear the cached answers.
7. Release the engine and callable. Both weak references must expire now.
8. Explicitly run cyclic collection.

Check every tuple, integer type, value and order, then drop each reply
before sampling. Fixed buffers count evaluations by question ID and
reads by input ID. Compare all counters with independent paths after
tracing, then save totals and SHA-256 of the two consecutive histograms
as little-endian unsigned 32-bit counts. Require zero callbacks outside
the first and refreshed requests. For chains, refresh a question if its
path down to level zero touches the edited input. D and Masked fold
indices modulo 1,024, so the prediction for those two includes aliases.
For kits, refresh every quote and its shared fee once.

## Interpretation

Trace counts include temporary Python callback, counter, checking,
sampling and reply work. Tracer metadata, interpreter stacks, allocator
slack, prebuilt inputs, imports, builds and untraced native allocations
are outside the comparison. A positive remainder after release can
include interpreter caches. The counts do not establish a leak, physical
memory use, throughput or statistical significance. The cases exercise
specific occupancy and dependency patterns with one edit each.
