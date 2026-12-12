# Fresh-process cost of exporting complete dashboards

Does the optional, prebuilt native writer help when a program must start a
new Python interpreter and deliver the complete replies? Compare one pass
over four measured project histories with 32 passes inside the same
process. This is a fixed-input follow-up using the published
[dashboard projections](../../package/real/README.md).

## Reproduce

Run these commands from this directory in the matching checkout. Recording
requires a trusted local build environment, standard GIL-enabled CPython
3.10+ on macOS or Linux, matching development headers, a C11 compiler and
hard link support in the temporary directory. The [builder](../native/build.py)
chooses the compiler from `CC` or the interpreter configuration and uses
`SDKROOT` or `xcrun` on macOS.

```sh
python3.13 -I -B -S trial.py --out py313.json
python3.15 -I -B -S trial.py --out py315.json
python3 -I -B -S trial.py --verify py313.json
python3 -I -B -S trial.py --report py313.json py315.json
```

Choose new recording paths. To smoke test the setup use
`python3 -I -B -S trial.py --quick --out smoke.json`. This exercises the
same four histories with one and two passes and just one scored round.
Keep smoke results separate. Replay and Markdown generation need Python and
the source files in the checkout. Neither runs a compiler or a benchmark
nor imports the package or extension.

## Fixed stream

Select the four `_history` entries returned by
[workload.py](../../package/real/workload.py) in requests, flask, pytest,
speedups order. Each contains a 145-label tuple and 16 value tuples.
Prepare one compact ASCII JSON array of these four label and row pairs
before launching any workers. Each child reads the same 75,250 bytes
from that file once and converts the labels and value rows to ordinary
tuples. The parent does the projection and hashing outside the timer.

Each pass processes all four projects in order, constructing a new writer
or direct layout for each, with one complete output line per revision.
The four layouts have the same names. No writer survives a project boundary.
The longer condition replays the identical prepared inputs in memory.
There are no new data points, file reads or independent histories implied by
this repetition. One pass emits 64 lines and 233,585 bytes. Thirty-two passes
emit 2,048 lines and 7,474,720 bytes.

## Four worker paths

* **JSON** sorts label indices once per project and gathers values in that
  order with `operator.itemgetter`. One configured compact
  `json.JSONEncoder` handles all 16 lists of label and value pairs.
* **Layout** also sorts once. It pre-escapes the names and punctuation,
  fills every value position on each request with a quoted string, decimal
  integer or null, then joins and encodes the whole line.
* **Package** uses `from speedups import FixedRows` and calls the checked
  `encode` method. This includes the package's eager imports. The worker
  imports a temporary copy of the checkout's Python modules with no
  pre-existing package bytecode.
* **Native** uses `from _fastrows import make` on the prebuilt file and
  calls the checked `encode` method. It bypasses the optional helper in the
  installable package. The measured cost applies to an application that
  imports the built extension directly.

Both direct controls rely on valid input. They do no additional scalar or
schema validation. The two checked methods can reuse unchanged fragments
within each project. All four paths load JSON for the prepared input,
return complete compact ASCII JSON lines and write each line through
buffered standard output. The worker is an embedded script written to
a temporary file. Reporting and build modules stay in the parent.

## Clocks and order

1. Call `build.build` once. Record that wall time separately, including
   compilation and linking. One fresh interpreter then measures the first
   direct extension import after loading JSON and setting the module path.
   This setup observation excludes interpreter startup. Keep the same
   physical library for all native runs.
2. Before each child starts, open a regular file for its standard output,
   truncating it to zero. Measure `subprocess.run` with
   `time.perf_counter_ns` in the parent. The command is the recording
   interpreter with `-I -B -S worker.py METHOD PASSES input.json MODULES`.
   It runs in the private temporary directory. The clock includes process
   creation, initial imports, input reading, tuple construction, all
   layouts and replies, output writes, final flush, process teardown and
   the parent's wait. Each native child imports the library afresh.
   Compilation and the setup probe are excluded from these clocks.
3. After each successful exit, compare **every byte** with an independent
   per-row sorted `json.dumps` reference for every pass and reject any
   missing or extra data. Record observed byte length and SHA-256.
   The file is read back outside the clock. There is no `fsync`, pipe
   consumer or cache reset. The timings include buffered output to a local
   file and can benefit from warm filesystem caches.
4. For each condition, exclude one measured warmup per method. Time eight
   rounds of all four methods, one process at a time. Alternate the order
   of the short and long blocks each round. Within each condition, every
   method occupies each position twice and every ordered pair of distinct
   neighbors occurs twice within a scored block. Retain all 72 ordered
   samples including warmups. Report medians of whole-process times and
   ratios of medians. Select the faster direct control by its median per
   condition before counting strict native wins in matched rounds.

## Evidence and limits

The runner pins the core writer, native source, builder, projection,
prepared data and reference output. Each record also identifies this
runner and plan, the built binary and all staged package modules by
SHA-256. The historical module list documents import overhead at recording
time. Only `fixed.py` is pinned within that package, so later changes to
its initializer or other modules can change new measurements without
invalidating the archived record.

Offline checks rebuild the expected inputs and replies, rederive the
schedule, and verify clocks are positive integers, observed lengths and
digests match, and the overall record checksum holds. They cannot prove
the elapsed times or authenticate a recording. Import support, build
costs, interpreter versions, existing bytecode, disk behavior and the
output destination can all affect transfer. These measurements cover
complete processes on specific prepared inputs. The shorter and longer
conditions give no universal break-even threshold.
