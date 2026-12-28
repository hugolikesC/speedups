# Benchmarking a composed accelerator

[All accelerator studies and verification commands](INDEX.md) · [Package guide](../../docs/accelerator.md)

A dashboard updates a few data fields. Its next request contains a mix of new and repeated items. Each needs a score followed by a transformation. Some applications must also rank the results. This study asks whether one public accelerator recipe helps when the entire response matters.

The [plan](PLAN.md) locks the panel, methods, exact comparison rules and timing boundary. See [controls.py](controls.py) for the runnable controls, [oracle.py](oracle.py) for the independent reference, and [study.py](study.py) for the timed call. The driver imports a [frozen copy of the portable entry point](frozen/speedups/accelerator.py) and its two dependencies, copied byte-for-byte before admission. Only map, watch, then and top are exercised here. Other adapters require the full package. Application inputs and workload code are trusted local test material. No network, native build or third-party packages are needed.

## Published measurements

[Short report](SUMMARY.md) · [Full results](RESULTS.md) · [CPython 3.13 timings](py313.json) · [CPython 3.15 timings](py315.json) · [Eligibility](eligibility.json) · [Source lock](sources.json)

All 99 applications completed. The program reduced callback counts substantially on ordinary streams. It won consistently against direct recomputation in 52 applications and met the stricter 2× and adverse criteria in 15. Against the fastest alternative it achieved no repeated wins. The distinction matters when comparing an existing application with a general library. Measurements used CPython 3.13.18 and 3.15.3 with the GIL on macOS arm64. The nine groups of eleven were interleaved between versions, with the starting build alternating. Project timing jobs ran one at a time on a shared machine. Host activity can affect close comparisons.

## One interface across three families

Each submitted `CODE/workload.py` provides `label()`, `cases(seed)`, `score`, `post(value)` and `special(payload)`. RANK also provides `k()`. Labels contain 1–60 ASCII letters, digits, spaces or hyphens. The cases function returns a plain dictionary with two keys in order, `ordinary` then `adverse`. Each maps to a payload `(initial, frames)`. Use deterministic local randomness for positive seeds below 2³¹.

* Initial state is a tuple of distinct `(field, value)` assignments with at most 128 fields. Names contain 1–32 ASCII letters, digits or underscores. The set of fields stays fixed.
* Each of 8–48 frames is a pair `(changes, items)`. Replace values of existing fields before evaluating that frame. Include at most one replacement per field. Requests may repeat and order matters. There are 8–2,048 items per frame and 1,024–24,000 per stream.
* The collections inside a payload and its result must be plain tuples. Items, values, scores and post results are plain integers with absolute value below 2⁶³. Boolean values fail the integer check. Each complete ASCII representation must fit within 1 MiB.
* PLAIN has empty initial and change tuples. Each frame returns `tuple(post(score(item)) for item in items)`.
* WATCH and RANK have at least one field. Their `score(item, read)` may consult current values through `read(field)` only. The function must be deterministic, must not retain the reader, and may vary its reads based on earlier answers. WATCH returns the transformed values in order.
* RANK returns the indices of the k largest transformed values, decreasing by value and breaking ties by increasing position. Two equal items can both win. Positions start at zero in each new frame. Width is constant from 1 through the smaller of 256 and the shortest frame.
* Each solver returns one tuple containing all ordered frame tuples. A specialist may use appropriate domain algorithms. All processing must be online, with no inspection of later frames, retained answers, hidden input-dependent setup, precomputed indexes or input mutation. Use visible seeds 1 and 2 for local checks.

The measured Integrated operation is equivalent to the following WATCH example. PLAIN and RANK follow the corresponding branches in [controls.py](controls.py).

```python
from speedups.accelerator import Accelerator

def solve(score, post, payload):
    initial, frames = payload
    engine = Accelerator(capacity=4096, strategy="auto", verify=False)
    operation = engine.watch(score, dict(initial)).then(post)
    return tuple(operation.apply(items, dict(changes)) for changes, items in frames)
```

## Why the cross-frame control is correct

Across records each item against every field it reads while computing a miss. A later effective replacement of a watched field removes each interested item's stored answer before the next request. If an item survives, all the fields read on its last computation still have the same values. Determinism implies the same first read, then the same second read conditional on the first, and so on through completion. Branch changes therefore cannot cause stale hits. A method that reads no fields can keep its value until the stream ends.

Historical subscriptions can remain after an item changes branches. Such a subscription may cause unnecessary recomputation. Clearing one field's notifications is safe because all of its subscribers were just invalidated. Each registered edge is removed at most once before being added again. The cache uses space proportional to the distinct items, distinct raw scores and retained field-item edges during the stream. This can exceed the fixed-capacity accelerator's storage. Neither implementation observes later frames during setup.

## Software checks

Run from `benchmarks/accelerator/` using CPython 3.10 or later. The software test builds a temporary checkout with an in-memory stand-in for the API. It uses deterministic counter values in place of clocks. It exercises schema boundaries, ranking ties, read guards, branch switches, repeated updates, position restoration, schedule balance, exact gate thresholds, failed methods, source changes, batch assembly and replay.

```sh
python3 -I -B -S -bb -X dev check.py
```

## Reproduce a release

Retain the existing sources and admission records. Verification and the report check the freeze, job identities, complete registration, schedule, positive duration arrays, counter consistency and any batch hashes without importing applications. Replay also runs code on the current interpreter, checks complete answers against a freshly computed oracle, and reproduces diagnostic counts. Each successful stream gets one call per method and a separate work pass. A late failure replays the full schedule until the failed pass. For a version-specific result use its original interpreter.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --verify py313.json py315.json
python3.13 -B -S driver.py --replay py313.json
python3.15 -B -S driver.py --replay py315.json
python3.13 -B -S tables.py --check RESULTS.md
```

## New recording

Begin in a fresh study directory without prior records. The default layout is `CODE/workload.py` beneath this directory. Before opening held code, hash those files in place or pass `--held-directory DIR` to point at a separate root. If using an alternate location, use the same option for every command below or copy the unchanged application directories beside the driver after freezing.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --freeze
```

Publish the lock before admission. The full check generates `eligibility.json`. Run `--check A` for a single visible-seed diagnostic without creating admission evidence. The full check retains missing and failed slots. Repeating the check compares with existing evidence. No existing recording is overwritten.

```sh
python3.13 -B -S driver.py --check
python3.13 -B -S driver.py --measure --out py313.json
python3.15 -B -S driver.py --measure --out py315.json
python3.13 -B -S driver.py --verify py313.json py315.json
python3.13 -B -S tables.py > RESULTS.md
```

For shorter processes, replace a whole-build measurement with all the contiguous batches of one partition. Use the same partition on both interpreters. The example uses nine batches of eleven slots on 3.13. Also supported are 3, 11 and 33 batches.

```sh
for i in 1 2 3 4 5 6 7 8 9
do
    python3.13 -B -S driver.py --measure --batch "$i/9" --out "part-313-$i.json"
done
python3.13 -B -S driver.py --join part-313-*.json --out py313.json
```

Run the processes sequentially. Each merged file preserves the input record digests. Structural verification reconstructs each batch from the merged data and rechecks its digest. Both verification and replay also accept a single partial file. Tables require complete paired files, either by default or supplied in 3.13 then 3.15 order.

## Record interpretation

Each file contains `record` and the SHA-256 of the sorted compact ASCII JSON for that inner record. Files must stay below 3,600,000 bytes. Checksums identify consistent evidence. They cannot authenticate elapsed times or enforce the absence of hidden work inside arbitrary trusted modules.

Each successful entry stores four jobs keyed by seed and traffic. The first `order` row is an excluded warmup. The ten rows of `ns` align by position with the ten remaining order rows, each cell covering a full stream in nanoseconds. A single job failure removes the entire application from paired statistics. The report retains a diagnostic. Inspect the failure register even when the measurement command succeeds.

`info` stores input and output hashes, the number of requested positions, summed per-frame distinct items, stream-wide distinct items and raw scores, effective writes and the direct reference's field reads. `work` stores the independent score and post call counts plus the distribution of observed accelerator strategies. A lower call count alone does not imply a lower complete-stream time.
