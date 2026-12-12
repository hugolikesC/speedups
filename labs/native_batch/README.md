# Native batch calls with optional exact reuse

**Useful for long-running jobs with many repeated keys.** On CPython 3.15,
reusing answers for 4,096 Unicode titles drawn from 64 values took 242 µs.
A fresh Python `functools.cache` took 315 µs and was the strongest Python
control. Compiling and loading the extension once took 909 ms on that run.
A one-off batch favored Python by a wide margin.

For *unique* integers, the Python list comprehension beat both native
modes on CPython 3.13 through 3.15. The direct C loop has to make a safe
snapshot and still calls the Python function once per element. There is
no automatic chooser. Both modes are explicit.

## Using the optional extension

Run from this lab with a GIL build of CPython, matching development
headers and a C11 compiler. Importing [build.py](build.py) is inert.
Calling `build()` explicitly compiles [native_batch.c](native_batch.c)
in a temporary directory, loads it and removes the files. Keep the
returned module for the life of the process.

```python
from build import build

native, setup = build()
print(native.direct(abs, [-4, 3, -4]))          # [4, 3, 4]
print(native.reuse(str.upper, ["a", "b", "a"]))  # ['A', 'B', 'A']

rows = [["  Café ", 11], ["Shelf", 9], ["  Café ", 25]]
def first(row):
    return row[0]

def label(row):
    return row[0].strip().casefold()

print(native.reuse(label, rows, key=first))     # ['café', 'shelf', 'café']
```

- Both calls require an exact built-in list and a one-argument callable.
  `direct(fn, rows)` takes positional arguments and calls `fn` once
  per position in order. It preserves individual return references.
- `reuse(fn, rows, *, key=None)` uses the input itself as a dictionary key
  or calls `key(row)` once per position. All keys in a batch must have
  the same exact type, one of `int`, `str` or `bytes`. Booleans, subclasses
  and mixed types raise `TypeError`. A projected row may be unhashable.
- Use stable inputs and pure functions. Equal keys must guarantee
  interchangeable answers. Reuse calls `fn` on the first occurrence of
  each key, then returns the very same answer object on hits. Prefer
  immutable answers whose identity is irrelevant. A projection that drops
  a field used by the calculation can silently give the wrong answer.
  The table is local to one invocation.
- A failure stops the batch, releases internal references and propagates
  the exception. Side effects of callbacks that already ran cannot be
  undone. Keys are checked as encountered. There is no retry in Python.

## What the native code owns

With the GIL held, the routine copies one owned reference per position
into a private C array before any user callback. It never keeps a pointer
into the original list across a call. Each result replaces its own input
reference. Once all calls succeed, the routine transfers those references
into a new list without running callbacks during the fill. This gives a
shallow snapshot of the original sequence. Mutable elements remain shared.

Calls use `PyObject_CallOneArg`. Dictionary hits use `PyDict_GetItemRef` on
3.13+ or immediately acquire a strong reference after
`PyDict_GetItemWithError` on earlier versions. Exact keys keep user-defined
hash and equality methods out of that lookup. Hash collisions still require
equality checks and can slow the table. Cleanup saves the current exception
before dropping answers that may run finalizers. The C loop retains the GIL,
checks signals periodically and permits normal Python callbacks to re-enter.

Peak pointer storage beyond the input includes a private pointer per
position and the result list during transfer. Reuse also holds dictionary
entries for all unique keys until the loop finishes. There is no eviction
policy or streaming interface. Huge unique batches can use substantial memory.

The loader accepts POSIX GIL builds of CPython 3.10–3.15. It uses the active
interpreter's `LDSHARED`, `Python.h`, `-std=c11 -O3 -fPIC`, and on macOS
obtains a missing SDK path through `xcrun`. Free-threaded builds, Windows,
other interpreters and the limited ABI are outside this experiment. The
tested host was arm64 macOS with Apple Clang. Versions 3.11 and 3.12 and
other POSIX platforms remain untested.

## Measurements

Each multiplier below divides the fastest Python median by native reuse's
median for the same case and interpreter. Values above one favor reuse.
Setup is a single separate wall-time observation including compiler launch,
linking, loading and temporary cleanup. Different toolchains and host load
can dominate setup. The version columns describe separate runs on one machine.

CPython | Setup | Unique integers | Repeated integers | Repeated bytes | Repeated titles | Repeated records
---|---:|---:|---:|---:|---:|---:
[3.10.22](py310.json) | 670.5 ms | 0.593× | 1.859× | 1.729× | 1.204× | 1.373×
[3.13.18](py313.json) | 223.0 ms | 0.454× | 1.748× | 1.378× | 1.250× | 1.167×
[3.14.8](py314.json) | 1,359.0 ms | 0.446× | 1.467× | 1.321× | 1.295× | 1.180×
[3.15.3](py315.json) | 909.5 ms | 0.440× | 1.478× | 1.461× | 1.301× | 1.198×

The complete CPython 3.15.3 table gives warm median wall microseconds
per **whole batch**, including constructing any per-call cache, copying
input references in the native modes and materializing the output.

Case | map | comp | get | try | group | cache | direct | reuse
---|---:|---:|---:|---:|---:|---:|---:|---:
tiny | 1.33 | 1.12 | 1.67 | 1.88 | 1.92 | 2.67 | 1.21 | 1.12
int-unique | 1065.63 | 813.48 | 2353.98 | 5023.85 | 2314.35 | 2298.77 | 993.17 | 1850.46
int-mixed | 1064.90 | 812.79 | 2312.31 | 4212.48 | 2390.10 | 2132.10 | 991.25 | 1658.81
int-repeat | 1074.52 | 805.40 | 1125.52 | 938.10 | 1293.10 | 1039.54 | 1004.75 | 545.08
bytes-unique | 2053.77 | 1942.29 | 3359.00 | 4652.52 | 3365.85 | 3819.75 | 2066.10 | 3026.15
bytes-repeat | 1950.71 | 1917.10 | 891.00 | 795.67 | 1023.62 | 920.88 | 1939.23 | 544.65
title-unique | 6368.25 | 6382.44 | 6819.35 | 7120.02 | 6700.73 | 6758.73 | 6343.06 | 6696.42
title-repeat | 6320.19 | 6291.52 | 346.02 | 318.75 | 353.62 | 314.77 | 6289.15 | 241.85
record-unique | 6339.94 | 6317.00 | 6876.23 | 7177.06 | 6963.17 | — | 6308.92 | 6707.75
record-repeat | 7445.73 | 7504.31 | 461.54 | 428.98 | 608.50 | — | 6931.88 | 358.17

On repeated titles, reuse beat the winning Python control in 15 of 16
paired rounds. On projected repeats it won 12 of 14. On unique integers
and mixed integers it lost every round. The tiny case is sensitive to timer
overhead. Against the fastest Python medians, the measured 3.15 setup would
cost about 3,494 repeated integer batches or 12,473 repeated title batches
at the observed warm savings. This extrapolates one setup observation and
assumes stable workload and timings. No memo survives between calls.

## Benchmark and checks

[bench.py](bench.py) uses local synthetic data. Integer batches add 19 to
32,768 values. The mixed case has 24,576 keys and the repeat case has 64.
Tiny has 16 rows and four keys. Byte batches extract a normalized path
segment from 16,384 records, with 128 keys in the repeat case. Text batches
turn 4,096 titles into URL slugs, either directly or via unhashable records
with varying metadata and an explicit title projection. Repeated text
batches have 64 keys. The unique cases change every key.

Controls include `list(map(...))`, a comprehension, two one-pass Python
memos using `dict.get` or `try/except KeyError`, grouping with a final lookup
pass and a newly created `functools.cache` where rows are hashable. All
memoized record methods pay for every projection. The fastest Python
method is selected separately per case with hindsight.

For every timed call, fresh rows in the same shuffled order are generated
outside the timer. The function runs on a separate reference batch before
timing. An initial measured sweep is stored separately. Two shuffled
rotations then give each method each ordinal position twice, 16 trials
per method or 14 for records. CPU and wall times include the call through
return. Output checking and separate call-count checks are untimed.
The JSON records store order, timings, setup and source hashes. These
deterministic examples do not establish a speed guarantee on other data.

[check.py](check.py) passed under the debug allocator on all four recorded
versions. Each run compared 216 generated batches with 73,011 positions.
The checks cover collisions, falsey results, exact types, aliases, weak
references, refcount stability, interrupts, nine exception cleanup cases,
finalizers that invoke the extension and callbacks that resize the source
from another thread. Deliberate mutations test safety outside the intended
pure workload.

## Reproduce

Read and verify all saved runs without compiling.

```sh
python3 -B compare.py py310.json py313.json py314.json py315.json
python3 -B bench.py --report py315.json --metric cpu
```

Request a temporary build only for a new test or measurement. Repeat with
the desired interpreter. The benchmark seed is 814922.

```sh
PYTHONMALLOC=debug python3 -B -X dev check.py --build
PYTHONHASHSEED=186917 python3 -B bench.py --build --json > local.json
python3 -B compare.py local.json
python3 -B bench.py --report local.json
```
