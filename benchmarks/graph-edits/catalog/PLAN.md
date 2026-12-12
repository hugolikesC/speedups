# Transfer to directory catalogs

Can a graph strategy selected on generated streams reduce the cost of
maintaining file catalogs across real revisions? Use the [graph study](../PLAN.md)
choice without reselection. Run this comparison only after the main test.
The four repository histories are familiar. Treat them separately from
the blind study and from each other.

## Inputs and scope

Use the same 16 pinned revisions each of requests, flask, pytest and
speedups as the [live Git study](../../../labs/history/live/PLAN.md), in
that order. The [catalog](README.md) covers **all regular files**. The
first snapshot fixes the monitored directories, their input slots and
the ordered target list. Subsequent changes supply exact replacement
manifests. Large byte strings are allowed. Each answer includes every
monitored directory, even when no input changed.

Record one diagnostic `build_ns` interval per project around `catalog.build`.
It includes Git tree listings, path grouping, input generation, exact edit
discovery and an independent full reference for every snapshot. Exclude
this interval from rankings. It includes work needed only for checking
and is not a production preprocessing estimate. An improvement in graph
time alone establishes no improvement in a complete Git job.

## Protocol

Use the graph source pins and require the committed choice to agree with
the original CPython 3.13 development record. Compare Full, Reachable and
A through F. Use the original choice on both CPython 3.13 and 3.15.
Compare engines on identical inputs with no catalog-specific changes.
Each engine sees the initial graph and then one edit at a time.

Use the shared schedule keyed by the lowercase project name. Exclude
round zero, the warm pass, and retain eight balanced rounds. Each method
appears once per position and immediately before each other method once.
The measured interval includes engine construction, initial work, all
16 complete target tuples and engine release. Retain all tuples until
the interval ends. Check exact types and contents against the independent
catalog reference. Check the input fingerprint after each method.
Compute callback counts separately using the graph study's wrappers.
The timed callbacks are the original functions.

Report medians of per-project engine times, comparisons of the fixed
choice with the faster full traversal and A, and the best candidate in
hindsight. Label any ratios of sums across these four projects separately
from the main study. Report losses. One project history supplies a single
stream, regardless of the number of repeated rounds.

## Reproduction and verification

From the repository root, set `projects` to the directory containing
trusted local SHA-1 repositories named requests, flask and pytest.
The current checkout should contain the pinned speedups history.
Use a new output path for each interpreter.

```sh
script=benchmarks/graph-edits/catalog/trial.py
PYTHONHASHSEED=280173 python3 -B "$script" --projects "$projects" --local . --out NEW.json
python3 -B "$script" --verify NEW.json
```

Each case saves the manifest inputs and edits as compact ASCII JSON
compressed with zlib and encoded in Base64. These public records include
path hex, modes and blob IDs. They omit file bodies and Git author data.
The archive records the unpacked byte count and SHA-256. Replay checks
both and enforces a 32 MiB unpacked ceiling per project.

The verifier uses no Git process or clock. It reconstructs the graph,
regroups the manifests and recomputes independent answers for all frames.
It reruns counted and original callbacks, then checks evidence, source
pins, frozen choice, revision IDs, schedule and positive clock fields.
The saved observations support offline consistency checks. Confirming
their correspondence to actual Git objects requires the source histories.
