# Finding a faster finite-state event loop

Consider a counter that saturates between zero and three. An arrival increments it and a departure decrements it. Three departures in a row force the state to zero regardless of the previous history. Other transition tables retain information about the original state indefinitely. Is one implementation competitive across both kinds of behavior?

This comparison chooses a single portable C kernel on the [parent applications](../README.md), then measures that fixed choice on fresh ones. Each independent history needs only its final state. The [plan](PLAN.md) fixes the operations, assignment, validation, schedules, controls and decision rules before timing.

## Local checks

Start in `benchmarks/general/convergence/next/` with regular GIL CPython 3.10 or later, its development headers and a C11 compiler on macOS or Linux. No third-party packages or installation steps are needed. The standard-library helper builds a temporary local extension. Use only trusted and reviewed sources. This runner executes native code and Python modules with local process privileges.

```sh
python3 -I -B -S -bb -X dev check.py
```

This test uses synthetic events, temporary application modules and two separate copies of the Plain4 solver as mock submissions. The rejected mock contains a compile error to verify exclusion. It checks the oracle against a direct scalar fold, exercises validation, aliases, empty streams, extreme bounds, decision ties, source drift and rejection, and rehearses replay with integer counters in place of a clock. No real generator or submitted C kernel is opened by this test.

## Reproduce a release

Use the original checked-in evidence for verification. A local build and execution of the pinned workload modules are required for `trial.py` verification. Run one record at a time or pass a list. Add `--held-directory DIR` if the fresh `CODE/workload.py` folders reside outside `applications/`.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --verify development.json
python3.13 -B -S trial.py --verify py313.json py315.json
python3.13 -B -S trial.py --replay development.json py313.json py315.json
python3.13 -B -S tables.py --development --check DEVELOPMENT.md
python3.13 -B -S tables.py --check RESULTS.md
```

Verification checks current sources, runtime fields, method and job coverage, schedules, raw timing shapes, preflight and the complete ordered results. It regenerates and checks each supplied phase once. Replay additionally executes every scheduled call for each distinct phase on the current interpreter without taking timings. The transfer schedules and inputs are identical across builds. To exercise another interpreter, run the commands there too. `tables.py` performs structural checks and recomputes selection and statistics from records without a compiler. It does not execute the application modules. A checksum cannot establish that timings are authentic.

## New recording

Use an empty evidence directory within a fresh copy of this study. Keep the parent sources in place. Review each submitted file under `kernels/CODE/kernel.c` first. Record the outcome of separate native safety and differential checks. Do not compile a source suspected of unsafe behavior. Add `--reject "CODE=public reason"` at freeze for each declared exclusion. Missing files remain on the register.

For development, point `HELD` at the directory of 66 application folders. The freeze is limited to their file hashes. All subsequent commands in this block run without access to those folders. To use the default layout set `HELD=applications`.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --freeze --held-directory "$HELD"
python3.13 -B -S trial.py --check-dev
python3.13 -B -S trial.py --develop
python3.13 -B -S trial.py --verify development.json
python3.13 -B -S trial.py --lock
python3.13 -B -S tables.py --development > DEVELOPMENT.md
```

Publish the source freeze, development check, development record, `selection.json` and its report before unsealing. Copy application folders unchanged to `applications/` or pass the same `--held-directory` to the confirmation commands. The runner recomputes the original decision from development data and checks its exact identity.

```sh
python3.13 -B -S trial.py --check
python3.13 -B -S trial.py --measure --out py313.json
python3.15 -B -S trial.py --measure --out py315.json
python3.13 -B -S trial.py --verify py313.json py315.json
python3.13 -B -S tables.py > RESULTS.md
```

Use ordinary GIL builds on arm64 macOS for official measurements. Leave environment handling enabled. Freeze and timing outputs require new paths. Repeated checks and locks compare existing files and refuse differences. An application preflight failure is reported and retained in `eligibility.json`. A native answer disagreement aborts the study. The comparison path records the source identity, input hash, job, method, expected and observed states in `defect-*.json` where available. Preserve these files and any separate audit findings. A crash may prevent any diagnostic from being written.

## Implementations

A workload exposes `cases(seed)` returning a single-entry dictionary `{label: (table, histories)}`. The label and transition table are fixed. Each event row is an exact `bytes` object indexed by state. Each history is a pair `(start, events)` with a plain integer and a byte string. Use exact tuples for the rows, the outer histories collection and its pairs. The new application's `special(label, table, histories)` must compute all final states in order for every valid batch under that table, even if a batch could never arise from its generator. See the [original study contract](../PLAN.md) for all bounds.

A standalone submission uses this signature.

```c
#include <stdint.h>

void kernel(unsigned S, unsigned A, const uint8_t *const table[],
            unsigned H, const uint8_t start[], const uint8_t *const events[],
            const unsigned length[], uint8_t result[]);
```

For each `0 ≤ h < H` start with `x = start[h]`, apply `x = table[events[h][j]][x]` in increasing index order and write the final state to `result[h]`. Do not read outside the exact row or stream extents. Inputs are immutable and can alias. The output is a separate 128-byte buffer. Write only its first H bytes and assume no initial contents. Retain no data across calls.

The [builder](native.py) passes a different `-Dkernel=...` symbol to each translation unit and checks its prototype against [abi.h](abi.h). The [bridge](bridge.c) includes the parent's unmodified C validator and three original algorithms. Its adapters expose the same one-ticket call shape to Plain4 and every submitted method. The ticket retains both immutable inputs for the duration of the call. All calls hold the GIL. No memory safety or portability guarantee follows from a successful build alone.

## Inspect the evidence

Each JSON file contains `record` and the SHA-256 of its sorted compact ASCII JSON serialization. The checksum covers the inner record. Files must stay below 3,600,000 bytes. `development-check.json` and `eligibility.json` include all checked seeds, full integer answers and dimensions. Input identities hash the numbers of events in the alphabet, states and histories as three big-endian 16-bit integers, all table rows, then each one-byte initial state, four-byte big-endian stream length and event bytes.

Recording keys use `CODE/seed`. The `study.methods` array defines the index order. Each schedule character in `order` is one index in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`. The first entry of every `ns` array is the excluded warmup. Subsequent entries follow the listed rounds. Reported ratios above one favor the submitted method. The fastest control in each group is selected separately by hindsight on each job. The application specialist uses Python, so comparisons against it include the language difference.
