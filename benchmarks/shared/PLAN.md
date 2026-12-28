# Three consumers of an ordered record stream

Test the [shared store](README.md) with already identified record edits. One producer maintains the collection. Each initial request and each following event requires all three answers in order. The fixed alternatives run on the same eight synthetic streams. There is no selection or held-out stage.

## Inputs

Run these applications in the listed order, each with seeds **221459** and **771953**. Indices count records. A replacement supplies the half-open interval and new bytes pieces. A move gives a range and its destination after removal.

| Application | Initial records | Updates | Common work and requested answers |
| --- | ---: | ---: | --- |
| invoice | 1,280 | 48 | Split decimal order lines. Total units, net cents after discounts and highest net line. Local edits, insertions, deletions and a refresh without changes. |
| telemetry | 384 | 36 | Decode JSON instruments with twelve pressure readings per record. Sum the readings, count instruments exceeding their limit and find the peak. Replace individual readings or batches and add or remove instruments. |
| dispatch | 768 | 44 | Decode job records, plan the required attempts at a given yield, calculate costs and form scheduling constraints. Report total units, active energy and the ordered duration and finish time. Move ranges on three of every four updates and revise jobs on the others. |
| flash | 512 | 32 | Count bytes and zero bytes and find the highest number of erased bytes (0xff) in any 192-byte page. Replace the entire page set on each update. This deliberately tests high turnover and a cheap scan. |

The dispatch pair `(d, f)` advances arrival t to `max(t + d, f)`. Composing two pairs in order adds their durations and takes the maximum of the earlier finish plus the later duration and the later finish. This is associative. Changing the job order can change the answer. The reference instead simulates each arrival, wait and completion.

## Four methods

- **Independent** maintains one list and traverses it three times. Each consumer uses the same row transform independently, then selects its field. Each application declares the entire transformed row as its common operation.
- **Fused** uses the same producer and processes that row once per record in a single direct loop. It updates all three scalar accumulators together.
- **LRU** also makes one complete traversal. A bounded `functools.lru_cache` keyed by exact bytes stores the complete transformed row for all three consumers. Reordering keeps entries reusable.
- **Shared** registers one chain of common operations, three field projections and three ordered reductions in one store. It edits a balanced sequence and jointly requests the three results. The list methods use native Python list operations for the same edits.

Both caches have a 16,384-entry budget. LRU stores one entry per decoded row. Shared charges separately for maps and internal reduction results. The capacities need not consume the same memory. Hash matches require equality. No method sees later events during construction or in its calls. Application-specific implementations that can skip fields or exploit a different data layout may cost less than these common-operation baselines.

## Clocks and checks

Use regular GIL CPython 3.13 and 3.15 with `PYTHONHASHSEED=280173`. Each stream starts with one excluded warm pass in listed order. Then run two shuffled blocks of a four-method balanced design. Each block uses rotations of offsets 0, 1, 3, 2, so every method appears at every position once and every directed pair of neighbors occurs once. A fresh engine starts each pass.

For each method, prepare separate newly copied input byte objects before the clock. This prevents a prior pass from precomputing the hash of each piece. Full starts before construction and includes processing the initial records, list or tree maintenance, cache work, all answers after all updates and engine release. First starts at the same instant and stops after the initial three answers. Retain every ordered answer until timing ends. Exclude data generation, input copying, explicit collection before a pass and verification. There is no file reading, row discovery or search for edit positions inside this measurement.

Compare with independently recomputed formulas on full lists. Check nested types, values, length and order. Hash the length-framed input events and all reference answers. Record work with a separate instrumented pass. The first-stage byte total excludes hashing, equality checks and memory movement. Registration, tree construction and traversal can dominate cheap transforms. The producer already knows what changed. Starting from unrelated full snapshots could require a complete extra scan.

After **all** timing, run one separate pass per stream and method under `tracemalloc`. Begin tracing with the scenario and oracle already present. Copy the initial pieces and each event's new bytes as they arrive during this pass. Consequently a cache retaining an old supplied payload can contribute to the current allocation total. Read live and peak traced bytes after the final reply with the producer, cache and all replies alive. This excludes prebuilt fixture storage and misses allocations outside Python's tracing machinery. It does not estimate whole-process resident memory.

Use the middle pair of the eight scored durations for each median. Report sums, geometric means of paired ratios, strict wins, ties, losses and ranges. Show every stream. Ratios are baseline divided by Shared. The sums give greater weight to long jobs. The seeds repeat application designs. The records describe these programs, interpreters and machine.

## Run from this directory

```sh
python3 -I -B -S -bb test_trial.py
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --measure --out py313.json
PYTHONHASHSEED=280173 python3.15 -B -S trial.py --measure --out py315.json
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S trial.py --replay py313.json py315.json
python3 -I -B -S tables.py > RESULTS.md
```

Use fresh file names when recording. The test uses only small fixtures and synthetic clock readings. Verification regenerates data, exact answers, schedules, source identities and callback counts. Replay also runs every ordinary method again without clocks. Allocation values and durations vary between runs. Their recorded structure is checked. Neither a digest nor a replay can authenticate a timing observation.
