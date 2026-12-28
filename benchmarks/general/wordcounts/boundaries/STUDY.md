# Can faster edit detection accelerate complete word rankings?

The primary job is an existing service call repeated across the 58 published revisions of one document. It includes vocabulary discovery, initial counts, change detection and an ordered ranking at every revision. A separate synthetic comparison isolates edit detection. These are known inputs and constructed diagnostics. No application selection or holdout claim is involved.

## Complete stream

Use all 555,097 bytes of the public tools/verify.py history in its original order. The [frozen parent study](../PLAN.md) already includes this history as data and validates its version digests. No Git access or historical code execution is required. The initial sorted vocabulary has 176 identifiers. Return the first eight zero-based IDs at each snapshot, descending by occurrence count and then ascending by ID. The parent scanner and independent rank reference determine every answer.

| Method | Operation |
|---|---|
| Direct | Full regular-expression count and stable sort |
| Builtin | Full regular-expression count and heap selection |
| Package | Full regular-expression count, changed scores, existing TopK |
| Split | Full byte classification, splitting, counting and stable sort |
| WordRanking | Published package with its original changes and token cuts |
| PyPeel and CPeel | Same package with the historical block rule delegated to Python or C |
| PyBounds and CBounds | Same package with maximal equal ends before token repair |

The first four controls use the original parent bindings. Select their fastest complete-stream median separately for each runtime. The package comparison also reports WordRanking as an independent denominator. Use fresh private imports of the exact same words.py for the four variants. Bind only their module-local _gaps using the [adapter](seams.py). The actual package stays unchanged. The adapter call, recursion, memoryviews, seam repair, anchor checks and fallback decisions are charged. PyPeel helps expose adapter overhead. Different cut policies can result in different recount costs.

The parent loader checks against the original records from both runtimes. Before measurement compare all vocabulary scores and ordered replies on every package path. Require full agreement of the historical gap lists for matching policies, even for inputs where the size threshold would abandon a patch. Record the number of classified bytes separately. It includes full recounts and all old and new patch bytes plus separator padding.

Start each stream clock immediately before constructing its iterator and engine. Take the first timestamp after receiving and retaining the first answer. Finish after exhausting the stream and releasing its state, with all 58 replies retained. Compare the saved replies, including exact tuple and integer types, outside the clock on every pass. No method receives change hints or a future vocabulary.

## Exact boundary tasks

Use 148 deterministic batches comprising 3,556 independent pairs. Each call gets two complete immutable documents and returns four exact offsets. The order of priority is longest prefix, then longest remaining nonoverlapping suffix. Use the same answer contract for all methods. A 32-unit block policy alone cannot answer this task.

- **Scalar** compares individual units.
- **Power** probes descending powers down to one, prioritizing the prefix. It uses a memoryview for bytes and direct slices for text, plus endpoint and prefix checks.
- **Python** uses the maximal bounds fallback in fastdiff.py.
- **Native** calls the matching C extension directly.

The ordinary grid uses lengths 33, 4,097 and 65,537 with 64, 8 and 2 pairs respectively. Include bytes, Latin-1, BMP, non-BMP and mixed-width text. Vary substitutions at the start, midpoint and end, three-unit insertions, deletions, appends, two separated changes and a full rewrite. For the four same-width kinds include equal distinct objects and identity, reported separately. Add four individual 1,048,576-unit comparisons crossing bytes or mixed-width text with a middle substitution or insertion. All sizes refer to a base document. The mixed jobs cross ASCII and four-byte Unicode storage on ordinary CPython.

Each job uses a local Random seeded by the SHA-256 of its ASCII job key as a big-endian integer. Changed positions contain a mark absent from the base alphabet. This identifies the exact prefix and suffix by construction. Pin each batch's order, object-identity flags, input types, unit lengths, payloads and expected answers in the record. Text is hashed as big-endian UTF-32 with surrogate preservation. The clock includes all calls through starmap and creation of the complete tuple of answers. Exclude input construction, hashing and answer checks. Do not subtract loop overhead.

Use the faster of Scalar and Power as Python's comparator and the fastest of all three Python methods as Native's comparator, each per batch with hindsight. Report strict wins, ties, losses, extrema and geometric means of paired ratios. Exclude identity from the main aggregate. Report medians per pair for every batch, including losses.

## Clock and provenance

Freeze the plan, driver, tests, seven original prototype files, package sources and prior study identity before recording. Use one regular GIL CPython process at a time on one host, 3.13 and 3.15 separately, PYTHONHASHSEED=280173. Exclude imports, native compilation and loading, static bindings, fixture preparation and checks. Collect generation zero before each pass. Leave automatic collection enabled and allow warm interpreter and system caches.

Use one excluded warm pass and cyclic rotations of 0, 1, −1, 2, −2 and so on modulo the number of methods, followed by all reversed rows. Order rows by the digest of job key, pre-shuffle index and row. Nine ranking arms give 18 scored passes. Four boundary methods give eight. Each method occurs twice per position and each ordered neighbor pair occurs twice. Optional Python-only mode has seven ranking arms with 14 passes and three boundary methods with the design doubled to 12 passes. Keep modes separate.

Each record starts its duration arrays with the warmup. History entries hold total then first nanoseconds, and boundary entries hold total batch nanoseconds. Use exact sums of the middle two scored times for twice-medians. A single known application and related synthetic patterns cannot establish universal speed or cross-platform gains.

## Commands

Run in this directory within the matching source checkout. The self-test uses synthetic streams, artificial clock values and a temporary source lock. The complete correctness replay needs the checked-in history and uses no clock.

~~~sh
python3 -I -B -S -bb -X dev test_trial.py
python3 -I -B -S trial.py --verify py313.json py315.json
python3.13 -I -B -S trial.py --replay py313.json
python3.15 -I -B -S trial.py --replay py315.json
python3 -I -B -S tables.py
~~~

Use --freeze once before the original recording in a fresh directory without sources.json. Publish the manifest before measuring. Later reproductions keep that manifest.

~~~sh
python3.13 -I -B -S trial.py --freeze
python3.13 -I -B -S trial.py --check
python3.15 -I -B -S trial.py --check
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out py313.json
python3.15 -B -S trial.py --measure --out py315.json
python3 -I -B -S tables.py > RESULTS.md
~~~

Use new record names for reruns. Pass them as positional arguments to tables.py. Outputs of trial.py are created exclusively. Measurement, checks and full replay build a matching native library once in a temporary directory by default. They can use --native FILE with a trusted local build instead. Use --python-only for tests, checks and measurements without a compiler. Replay automatically follows each record's mode. Build IDs include the original interpreter ABI and library SHA-256. A later binary can differ by build location or toolchain.

Offline --verify and tables.py need no compiler. They check canonical record digests, source and input identity, oracle results, exact schedule and clock structure. Full replay also reruns all measured methods without sampling any durations. Checksums detect drift. They cannot authenticate the original run or its timing.
