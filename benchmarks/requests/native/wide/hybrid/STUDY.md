# Hybrid on the known wide-query suite

This is a follow-up on all 79 previously published streams. All applications, the earlier choices and their timings were available before this study. The group labels come from the archive. They confer no holdout status here. There is no new selection step.

[Hybrid](README.md) combines D's sparse allocation with E's exact reverse dependencies. The question is whether it saves elapsed time while invoking the same computations as E. Storage costs, the number of visited questions and the amount of invalidation can all affect the answer. These runs measure complete in-process work. They do not measure peak memory, installation or interpreter startup.

## Programs and controls

Use the [original drivers](../wide.py) and [additional generators](../confirm.py), including their original seeds and input order. Recheck the source pins and the archived decision. Require agreement with the exact SHA-256 record identifiers for both runtimes, including all stream metadata and prior native callback counts.

| Group | Streams | Control |
| --- | ---: | --- |
| test | 22 | Application specialists for eleven programs, two seeds each |
| project | 1 | A specialist for the source review pane |
| sealed | 6 | Application specialists for three programs, two seeds each |
| development | 50 | Checked Python on the 24 earlier streams, the Edited specialist on four project streams and specialists on 22 more streams |

The eight methods are NativeDirect, Masked, A, B, D, E, Hybrid and Control. The seven native methods implement the same checked interface. Control can exploit the specific application. It can compute an answer with zero calls to the supplied callback. The development Control column combines different kinds of work.

## Protocol

Use the previous balanced schedule with Hybrid occupying the old Trusted slot. Include one unscored pass per stream followed by eight scored rounds. Each method occupies every position once and immediately precedes each other method once in the scored rounds. Each measurement starts before constructing a fresh engine, applies the entire edit and request sequence, retains every ordered response and ends after releasing the engine. Afterward, compare every response's length, scalar types, values and order with the independent reference, then check the input signature.

Compile and load each binary once per group and interpreter. Record those costs and binary digests separately. Generate inputs, compute reference answers and count callback entries outside timing. Require E and Hybrid to execute the same ordered list of question IDs within every frame, including nested calls, on the instrumented pass. Discard those traces after comparison. Keep counts in the record. All seven native methods must reproduce their corresponding archived counts, using E as Hybrid's reference.

Report the sum of per-stream medians for each method, group and interpreter. Compute exact twice-medians as the sum of the fourth and fifth sorted durations. Divide each baseline sum by the corresponding Hybrid sum. Report strict wins, ties, losses and the range of individual ratios. List every faster alternative with its advantage on every losing stream. These workloads differ in cost, share some programs and run on specific machines. The aggregate gives more weight to expensive streams.

## Run from this directory

Use a trusted checkout, regular GIL-enabled CPython with matching headers and a C11 compiler on macOS or Linux. Keep bytecode writing disabled. First test the protocol and audit the binaries and applications.

```sh
python3 -I -B -S -bb test_study.py
python3 -I -B -S -bb study.py --audit
```

Run this loop once with each interpreter, CPython 3.13 and 3.15. Use an empty output location or new file names. The fixed hash seed must reach the interpreter, so omit environment isolation when measuring.

```sh
version=$(python3 -B -S -c 'import sys; print("%d%d" % sys.version_info[:2])')
for group in test project sealed development
do
    PYTHONHASHSEED=280173 python3 -B -S study.py --measure "$group" --out "$group-$version.json"
done
```

Verify records without a compiler. Replay additionally rebuilds the native engines and checks replies, counts and the E/Hybrid trace comparison. Neither command repeats the clocks. The renderer checks all eight records and cross-runtime agreement before emitting Markdown.

```sh
python3 -I -B -S study.py --verify test-313.json test-315.json
python3 -I -B -S study.py --replay *-31[35].json
python3 -I -B -S tables.py --all > RESULTS.md
```

Checksums detect changes to the recorded data. They cannot establish that reported durations were measured honestly. Binary hashes describe the recorded builds. A replay may use different compiler versions, headers and binary layouts.
