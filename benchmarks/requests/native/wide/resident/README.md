# How much memory stays resident in a native query worker?

[The allocation study](../memory/PLAN.md) traces allocator requests. A large
zero-filled table can reserve address space before a process writes many
of its pages. This companion test records live process measurements during
ordinary queries, cache clearing and destruction. See [the plan](PLAN.md)
for the fixed cases and run order.

## Collect on macOS

Use a trusted checkout, a 64-bit release build of GIL-enabled CPython
3.10+ with its matching headers and a local C compiler. Start on a quiet
Mac with ample free memory. Run from this directory with new output paths.

```sh
python3 -I -B -S driver.py --quick --measure smoke.json
python3 -I -B -S driver.py --measure full.json
python3 -I -B -S driver.py --verify full.json
python3 -I -B -S driver.py --report full.json > RESULTS.md
```

The smoke check uses 20 workers with smaller cases. The full matrix uses
60. The collector checks source digests and builds both C extensions once
in temporary storage through [the common helper](../native.py). Each worker
loads one extension, takes one case, then exits. A staged copy of this
directory may pass `--native PATH` to locate the trusted
`benchmarks/requests/native` directory. Do not load untrusted binaries or
use an instrumented interpreter.

The largest case makes 1,048,576 questions possible but requests 32 roots.
On this ABI the full Masked table requests 160 MiB, from 32 metadata
bytes and sixteen 8-byte mask words per question. [D](../D/README.md)
allocates cells and an index on demand. Both provide checked answers and
both run their ordinary clear and destruction paths. Those paths can
change residency even if the first request was sparse. The experiment
never attempts to page in unused memory.

The collector requires the normal macOS pressure signal via
`kern.memorystatus_vm_pressure_level`. It checks before the build and each
worker checks before loading, immediately before the measured run and
afterward. A worker also checks headroom before building its engine and
enforces the recorded peak limit at every checkpoint. The guards sample the
process without imposing an OS allocation limit. If a guard fails the run
stops with no complete output. Retry on a less busy machine.

## Read the results

The sampler calls `task_info` on the current task with
`MACH_TASK_BASIC_INFO` through the standard library's `ctypes`. It
preallocates one 48-byte result structure per checkpoint and retains three
64-bit fields in bytes.

* `virtual_bytes` is the task's virtual size. It includes mappings and
  reserved address space. Allocator reuse can hide logical allocations.
* `rss_bytes` is the resident size at that checkpoint, including resident
  code, shared mappings and any allocator-retained pages.
* `peak_rss_bytes` is the task's maximum resident size up to the checkpoint.
  It can include imports and transient allocations that predate the engine.

Read these as whole-process observations. They cannot isolate private
physical pages, the system's memory footprint charge, swap or allocation
ownership. Baseline subtraction helps remove stable overhead. Changes in
page residency, interpreter state and allocator behaviour remain. Changes
can be zero or negative even when the engine took new allocations.

Workers for both methods create the input tuple, roots and before/after
answer tuples before baseline. Each reply is checked for exact tuple and integer types
and exact ordered values, then discarded. Temporary dense tuples used
to select the partial case are released during preparation. Their pages
may remain in the allocator. The harness uses a small independent preflight
to prime code and check clear, rebuild and acyclic release. It never
prepopulates the measured engine.

## Replay anywhere

Use the same `driver.py` and `PLAN.md` bytes with Python 3.10+ and the
saved JSON. Verification and Markdown rendering need no native source
tree, binary, compiler or macOS calls. Both commands check the canonical
JSON checksum, source and build identities, schedule, case dimensions,
independently reconstructed root and answer digests, stage order by name,
page multiples, monotone lifetime peaks, release and headroom. The record
stores raw stage dictionaries for every trial. Method names, case names
and repetitions identify each process without saving machine paths or IDs.

Verification checks internal consistency. It cannot authenticate an
untrusted record, reconstruct the original binaries or remeasure past
memory use. The report summarizes the observations without a ranking
or performance threshold.
