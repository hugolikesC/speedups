# Reusing decisions as an integer setting changes

A solver sees one changing integer and a fixed dataset. Its only way to inspect the integer is comparison with ordinary integer bounds. That narrow restriction lets an online wrapper learn more from a call than exact memoization can.

Suppose the call at 83 took the true branch of `x >= 80`, the false branch of `x >= 100` and the true branch of `x != 90`. All settings from 80 through 89 follow those same decisions. The last test also permits 91 through 99, but reusing the entire 80–99 span would be wrong at 90. The [one-range control](controls.py) keeps just the component containing 83. Conditional bounds are safe by induction. After any prefix of equal branch decisions, determinism produces the same next comparison and bound. Preserving every comparison therefore preserves the complete answer.

This experiment tests 27 general admission, inference and reuse strategies on five public development streams. It locks one policy before a separately authored 72-application panel. Read [the analysis plan](PLAN.md) for costs, ordering, selection and decision rules. No result on this panel licenses replacing an arbitrary integer with a proxy. Arithmetic, implicit truth tests, identity, hashing, storing the setting or returning it can invalidate the argument.

## Reconstruct the published checks

Run from this directory with Python 3.10+ in a **trusted** checkout. All verification executes submitted code. No dependencies or compiler are required. Use regular GIL CPython with environment processing enabled for reproducing the records. Use the tagged 3.13 and 3.15 builds for corresponding measurements.

~~~sh
python3 -I -B -S -bb check.py
export PYTHONHASHSEED=280173
python3 -B -S trial.py --verify development.json py313.json py315.json
python3 -B -S trial.py --replay development.json py313.json py315.json
python3 -B -S tables.py --development
python3 -B -S tables.py
~~~

`check.py` uses invented modules, temporary files and a sequence counter instead of a clock. It never opens a submitted module or recording. `--verify` rechecks source pins, record digests, runtime slots, raw timing prefixes, order, references, witness calls, warmup results, diagnostic status and untimed solver counts. Late failures trigger the full untimed sequence. `--replay` always repeats every scheduled call without reading the clock. `tables.py --check RESULTS.md` compares regenerated Markdown bytes. Hashes protect against accidental drift. They cannot prove a duration was observed.

## Starting a fresh measurement

Keep the original records intact. In a separate source-only working copy put each proposal in `policies/CODE/policy.py`. Keep the unseen applications elsewhere, each at `CODE/workload.py` under one root. Use new output paths. The following shell commands expect `PY313` and `PY315` set to the two Python executables and `HELD` set to the held application root. Follow the ordering on one quiet Darwin arm64 host, one worker at a time.

~~~sh
export PYTHONHASHSEED=280173
"$PY313" -B -S trial.py --freeze
"$PY313" -B -S trial.py --enroll --held-directory "$HELD"
"$PY313" -B -S trial.py --check development
"$PY313" -B -S trial.py --measure development --out development.json
"$PY313" -B -S trial.py --choose
"$PY313" -B -S tables.py --development > SELECTION.md
~~~

Publish `policies.json`, `applications.json`, `development.json`, `choice.json` and the decision before opening the held applications. The two manifest files bind all slot names to source digests or explicit absence. The enrollment command hashes the held files. The chooser needs only their pins. It verifies the development record with a full untimed replay. Move the exact enrolled application files under `parameters/CODE/workload.py` before the next commands.

~~~sh
"$PY313" -B -S trial.py --check transfer
"$PY313" -B -S trial.py --measure transfer --out py313.json
"$PY315" -B -S trial.py --measure transfer --out py315.json
"$PY313" -B -S tables.py > RESULTS.md
~~~

Visible checks use seeds 1 and 2. They exit nonzero for recorded issues. Inspect and retain these diagnostics without changing frozen submissions. A failed source, solver, policy or specialist does not authorize a replacement. The measurement command keeps valid partial evidence and diagnostics. A failed manifest, invalid control on development, absent eligible policy or irreproducible record blocks a final selection or report.

## Interfaces and evidence

* `policy.make(solve)` returns an online callable. Solvers accept either a plain integer setting or a comparison witness. Settings lie in [0, 2⁶³−1]. Bounds are plain integers of any size. The policy must accept opaque, immutable and possibly unhashable replies.
* An application provides `label()`, `cases(seed)`, `prepare(data)`, `specialist(data)` and `reference(data, setting)`. The label is a short lowercase hyphenated ASCII identifier. The ordinary and adverse entries each give a fixed dataset and a tuple of 96–384 settings. Allowed values are exact nested tuples, integers of at most 63 magnitude bits, strings, bytes, booleans and None. Input limits are 20,000 leaves and 250 KiB of text and bytes. Answer limits are 1,024 leaves per setting and 200,000 per stream.
* [Guard checks](guards.py) include reflected and chained relations, wide bounds, equality holes, two simultaneous policies, saved opaque answers and a weak-reference sample of retained answers. The per-setting witness rejects common forbidden operations. No dynamic probe can establish every possible branch, detect all introspection or bound every policy's memory. Source review remains necessary.
* [Each job](engine.py) stores case and reply digests and a query count. The order array indexes the top-level methods list. `ns` stores one warmup followed by successful timed calls in round order. The method of a failed call has only its earlier successful prefix. A suffix `@0` denotes a setup failure or warmup, `@1` the first scored pass, and `@7` on development or `@11` on transfer the count pass. Mismatch positions within a stream start at zero.
* `calls[method]` gives total prepared-solver invocations and the subset receiving a non-plain-int argument in a separate run. The second number approximates proxy use. Special exposes no common solver and has no counter. The counters omit internal setup activity in the application and cannot compare the costs of different branch paths. The same commands run the fixed [controls](controls.py) and every eligible candidate.

Each JSON record is strictly below 3.8 MB. Reports keep missing and failed assignments in view, including adverse comparisons and small workloads where inference overhead can dominate.
