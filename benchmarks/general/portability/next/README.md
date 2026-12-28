# From one query at a time to one complete batch

The [plan](PLAN.md) fixes the controls, workloads and clocks. [Callback bounds](BOUNDS.md) explain which calls can be avoided and how the generator promises affect the answer. Keep the original comparisons and the fresh transfer separate.

## Local checks

Use the matching repository revision with the frozen parent trial and its CL and CE sources. Build with an ordinary GIL CPython, compiler and Python headers on macOS or Linux. The check can compile a temporary extension itself. It runs generated inputs, branch and collision probes, small exact certificates, callback exceptions and a synthetic trial with artificial clock ticks. It never opens any of the fresh application modules.

~~~sh
python3 -I -B -S -bb -X dev check.py
~~~

Run from this directory. Source comparisons and verification execute trusted local Python modules. Supply only the trusted extension built from native.c for the same CPython and architecture. Do not distribute or reuse an extension across interpreters.

~~~sh
root=$(mktemp -d)
lib13=$(python3.13 -I -B -S build.py "$root/lib13")
lib15=$(python3.15 -I -B -S build.py "$root/lib15")
export PYTHONHASHSEED=280173
~~~

For saved records, use

~~~sh
for panel in original fresh
do
    python3.13 -B -S trial.py --panel "$panel" --verify "$panel-313.json" "$panel-315.json"
    python3.13 -B -S trial.py --panel "$panel" --native "$lib13" --replay "$panel-313.json"
    python3.15 -B -S trial.py --panel "$panel" --native "$lib15" --replay "$panel-315.json"
done
python3.13 -B -S tables.py
~~~

Verify needs only Python and the trusted inputs. It checks source and enrollment hashes, both seeds, input and output digests, call predictions, schedules and integer durations. Replay additionally checks all methods using a local build. A rebuild can differ in binary bytes because of the compiler or linker. The recorded binary digest identifies what ran originally. Source hashes and record checksums cannot prove the origin of a binary or authenticate clock readings.

## Reproduce the design

All files are created exclusively. The following uses a fresh record directory. During initial enrollment --held-directory DIR permits hashing fresh modules as opaque bytes without importing them. The layout is CODE/workload.py under this directory when published, or under --directory DIR at each subsequent step. For a rejected fresh application use --reject CODE=reason with a public lowercase reason at freeze. Keep the previous manifest and choose a new path after any adjudication.

~~~sh
mkdir run
for panel in original fresh
do
    python3.13 -B -S trial.py --panel "$panel" --freeze --manifest "run/$panel.json" || exit 1
done
~~~

Record the source and enrollment digests before opening the fresh applications. Re-running after publication can reproduce the calculations. It cannot recreate the original information boundary.

~~~sh
for panel in original fresh
do
    python3.13 -B -S trial.py --panel "$panel" --manifest "run/$panel.json" --native "$lib13" --check || exit 1
    python3.15 -B -S trial.py --panel "$panel" --manifest "run/$panel.json" --native "$lib15" --check || exit 1
    python3.13 -B -S trial.py --panel "$panel" --manifest "run/$panel.json" --native "$lib13" --measure --out "run/$panel-313.json" || exit 1
    python3.15 -B -S trial.py --panel "$panel" --manifest "run/$panel.json" --native "$lib15" --measure --out "run/$panel-315.json" || exit 1
done
python3.13 -B -S tables.py --records run > run/RESULTS.md
~~~

Pass --panel original or --panel fresh to tables.py for only that comparison. Every job stores raw timing arrays in method order, a separate warmup entry, the scheduling matrix, exact evidence hashes and the diagnostic calls. Totals are sums of whole-job medians. A callback-count reduction does not establish a clock improvement.

## Implementation boundary

The Python and C implementations are experimental internal batch functions on valid, immutable input. They accept the callback, row tuple and request tuple. READ needs a deterministic function of field values that can operate on the indexed proxy. No observation of argument identity, type or instrumentation is allowed. FIND receives actual rows and projects exact Python integers. A failure propagates. No invocation cache survives the batch.

The C code uses public CPython APIs and fixed scratch arrays bounded by the study limits, with dynamically allocated Python answers. READ requires uniform row width at most 20 and at most 768 rows. FIND accepts at most 2,048 rows and 96 requests. Both guard sizes used for native indexing. The implementations trust the remaining domain rules and are intended for the main interpreter. Identifier grouping checks exact field equality even if hashes collide. Large collision clusters can slow open addressing. The fixed gates can mispredict duplication, and READ may incur extra proxy and group construction costs when the callback itself is cheap.
