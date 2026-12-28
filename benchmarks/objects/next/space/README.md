# How much memory does a compact JSON writer keep?

The [allocation plan](PLAN.md) compares A, B, Reuse, Strings and Joint on
12 synthetic records. It separates temporary allocations during encoding,
data retained by the writer, and UTF-8 copies attached to input strings.
It collects no timings.

## Run from this directory

Use a trusted checkout, standard GIL-enabled CPython 3.10+ on macOS or
Linux, a C11 compiler and matching Python headers. Each measurement needs
a new file name. Smoke runs use fewer fields and shorter strings.

```sh
python3 -I -B -S driver.py --quick --measure smoke.json
python3 -I -B -S driver.py --verify smoke.json
python3 -I -B -S check.py smoke.json
python3 -I -B -S driver.py --report smoke.json > smoke.md
```

For the full matrix, omit `--quick` when collecting.

```sh
python3 -I -B -S driver.py --measure allocations.json
python3 -I -B -S driver.py --verify allocations.json
python3 -I -B -S driver.py --report allocations.json > allocations.md
```

Only `--measure` compiles and runs the native writers. It copies each
source to a separate temporary directory as `A/objects.c`, uses the same
[build helper](../../build.py) and runs one isolated Python process per
writer. Input generation, reference encoding and tracing use the standard
library. Each measured record has fresh text fields. The expected replies
come from separate dictionaries. Every call must return exact compact
UTF-8 bytes in insertion order.

Verification and reporting need the matching sources but no compiler or
binaries. Both check the record checksum, source fingerprints, method
and case inventories, reference reply lengths and digests, and consistency
of the counters. Binary hashes identify the artifacts used during
collection. Without the original binaries an offline check cannot verify
their origin or reproduce the measured allocations. A given record
renders deterministically. Separate runs can have different counts.

The optional `check.py FILE` checks the fixtures, tests rejection of
malformed records including ones with recomputed checksums, and verifies
that changing JSON object key order leaves the report unchanged. It also
runs small Python writers with deliberate errors through the two traces.
These checks use no native library and write no files.

## Read the report

- **First call.** Compare `early` and `late` to isolate newline position
  at equal output length. The excess of the peak above live bytes at
  return can expose temporary allocations. A scratch buffer still held
  at return contributes to live bytes instead.
- **Reuse and shrinkage.** The first trace leaves the original input in
  the caller's hands. It repeats the first call, changes only the integer
  revision, then switches to a single revision field. Live differences
  subtract the reading after `clear()`. They can include retained output
  bytes, token tables, reusable buffers and interpreter bookkeeping.
- **Caller-owned strings.** The shallow size check sums string keys and
  string values separately before the first encode and after writer
  destruction. CPython may retain a UTF-8 view on a live string. Those
  bytes can already be in the trace. Do not add the two diagnostics.
- **Release.** A second trace starts before input construction and drops
  both the input and reply while keeping the writer. It then drops the
  writer without clearing it and runs cyclic collection. The JSON records
  all checkpoints. The report summarizes cleanup with maxima across cases.

Each cell comes from one trace of its kind. Stack memory, untraced native
allocations and allocator slack may be absent. These figures alone cannot
establish resident memory, leakage or a performance ranking.
