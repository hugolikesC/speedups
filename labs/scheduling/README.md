# Offline batch packing and scheduling

Use this directory independently with Python 3.10 or newer and its standard library. [The short summary](SUMMARY.md) gives the measured results and limitations. [The mathematical guarantees](GUARANTEES.md) cover the packing rule and its worst cases.

* **Packing** assigns jobs to batches under simultaneous work, size and count limits. The default accelerates an exact placement rule, including ties. There are optional lower bounds and a tiny exact solver.
* **Dispatch** constructs a timed schedule from known releases and durations. It enforces rolling quotas and concurrent occupancy with integer arithmetic.
* **Recovery** reconciles unordered results from local workers. A retry can send only missing IDs.

## Try it

Run from this directory.

~~~sh
python3 -B check.py
python3 -B plan.py pack pack.json --bound strong
python3 -B plan.py dispatch dispatch.json
python3 -B bench.py
~~~

Pass `-` in place of the filename to read JSON on standard input. The CLI prints JSON on standard output. It rejects duplicate JSON object keys, repeated job IDs, jobs that cannot fit, and invalid capacities. IDs may be nonempty strings or integers, excluding booleans. Integer 1 and string "1" are distinct.

The [packing fixture](pack.json) gives the pairs A+C and D+B and an isolated E. The lower bound proves three batches optimal. The [dispatch fixture](dispatch.json) starts A+C at 0 ms and B+D at 10 ms. It finishes at 15 ms, the lower bound for this trace.

## Packing

Each job specifies positive integer `work` and `size` and an optional string `lane`. Pick consistent units, such as operations and bytes. All members of a batch must share a lane. The two capacities and maximum job count apply independently to each batch. Input order breaks ties within each lane. Lanes appear in order of first occurrence.

~~~python
from packing import Caps, Item, pack, validate

jobs = [Item("A", 7, 2), Item("B", 3, 2), Item("C", 3, 7), Item("D", 6, 4)]
caps = Caps(work=10, size=10, count=3)
batches = pack(jobs, caps)
validate(jobs, caps, batches)
print([[job.id for job in group] for group in batches])
~~~

The `--method` switch chooses the algorithm in [packing.py](packing.py).

| Method | Placement |
|---|---|
| `auto` | Default. Exact first fit in decreasing order of the largest normalized demand. Uses the specialized paths below. |
| `scan` | Reference for the same order. Scans open batches, discarding permanently full ones. |
| `sweep` | Same decision as `scan` with an indexed lookup in O(log n) amortized time per job. |
| `balanced` | Tries evenly spaced columns in the sorted order at the volume lower bound. Keeps a feasible result, otherwise falls back to `auto`. Never uses more batches than `auto`. |
| `best` | Best fit using two sorted lists. Chooses the smallest residual in the job's dominant coordinate, then in the other, then earliest batch. |
| `next` | Appends in input order to the latest batch if it fits, otherwise starts a new one. Useful for low setup cost. |

All methods return the original jobs. The verifier checks IDs, weights, lanes, disjointness and capacity from scratch. Keep a reusable copy of a generator input if you plan to validate it afterward.

### How the index preserves exact placements

With work and size limits W and S, sort by descending `max(work*S, size*W)`. These integer cross-products avoid rounding. Among jobs where work dominates, work never increases. The analogous fact holds separately for size.

Maintain one index per dominant coordinate. A heap holds bins below the current threshold in that coordinate. As the threshold falls, promote bins whose residual is now sufficient. Active leaves of a maximum tree hold residual capacity in the other coordinate. Descending left first to a leaf meeting the second requirement finds the earliest eligible bin. Every placement updates both indexes. Because both weights are positive, a stale heap entry has a strictly obsolete residual and can be discarded. A full bin is disabled on both axes. Each update adds at most one entry per heap, so all promotions together take O(n log n) time. Storage is O(n). These estimates count arithmetic and ordinary ID dictionary operations at unit cost.

The default uses a scan below 96 jobs per lane. It can also chunk count-only inputs or process up to 16 runs of identical weights in bulk. A run fills each eligible bin as many times as possible before advancing, exactly as individual placements would. When one coordinate dominates for every job, capacity on that axis suffices and two heaps maintain first fit.

On mixed inputs with at most 16,384 jobs and at most 32 million logical mask bits per lane, `auto` can build cumulative bit sets of jobs fitting each distinct work or size cutoff. Intersect both with pending jobs and take the earliest set bit. This completes one bin at a time. Any job skipped in a bin remains ineligible there as space decreases, so completing bins in this order reproduces first fit. For n jobs and d distinct cutoffs across both axes the bit sets use up to n·d bits plus object overhead. Their operations touch multiple machine words. The size thresholds limit that cost. Larger mixed inputs use the two sweeps.

### Optimality and independent checks

For the first-fit rule above, a two-job cap gives an optimal packing. The same is true if no feasible triple exists. At a three-job cap the sharp worst-case ratio is 5/3. Across all count limits the uniform sharp constant is 3. See [proofs and tight examples](GUARANTEES.md). In particular, `optimality_proved: false` means a gap remains between the selected packing and the computed lower bound. A better packing need not exist.

* `--bound basic` uses a [pair solver](pairing.py) when a sufficient test excludes triples, and [volume, projection and incompatibility bounds](oracle.py) otherwise. The pair solver uses a different ordering and a tree over remaining jobs.
* `--bound strong` adds [matching bounds on selected subsets](matching_bound.py). These can take multiple additional sorting passes. Bounds are optional and disabled by default.
* [triples.py](triples.py) discards dominated points and tests intervals of candidate ranks. A true result certifies the absence of triples. A false result can be inconclusive at default resolution. Setting `parts` at least the job count makes it exact at higher cost.
* `oracle.optimal_count(weights, (W, S, count))` accepts up to 18 jobs in one lane. Pass `(work, size)` pairs. The exhaustive search can be exponential. [Independent tests](test_oracle.py) compare it to subset partitions.

## Timed dispatch

A [job](dispatch.py) has a unique ID, a nonnegative arrival time, a positive duration, nonnegative work and a positive number of seats, defaulting to one. All are integer quantities except the optional use of string IDs. Times are in milliseconds. Starting a job spends its full work and seats in the rolling window `(t - window_ms, t]`. It holds seats for `[start_ms, end_ms)`. The separate `inflight` limit caps occupied seats at every instant.

The default CLI policy `compare` selects between FIFO and `fit` by earliest completion, then p95 wait, then seat-weighted total wait. `fit` runs four work-conserving priority orders offline. They are `first`, `heavy`, `long` and `short`. The library function `dispatch.simulate` defaults to `fit`. FIFO can win by leaving capacity idle. The planner assumes known durations and cannot anticipate changes to the supplied trace.

The engine advances between releases, completions and quota expiries. For q distinct seat sizes the priority indexes use minimum-work trees by seat size or blocks of roughly √n jobs. A pass costs O(n·min(q, √n)·log(n+1)) with linear space. A separate verifier uses start-time prefix sums and an endpoint sweep. The makespan lower bound combines rolling windows, seat-time and release constraints. [The tests](test_dispatch.py) include direct tick simulation, deliberate waiting and a comparison of the two indexing strategies.

## Handling unordered or incomplete results

~~~python
from recovery import recover

def worker(pending_ids, attempt):
    for key in reversed(pending_ids):
        if key != 2 or attempt > 1:
            yield key, {"square": key * key}

out = recover([1, 2, 3], worker, max_attempts=2)
assert out.missing == () and out.submissions == 4
assert list(out.values) == [1, 2, 3]
~~~

[recovery.py](recovery.py) accepts identical repeats, rejects conflicting or foreign IDs, and copies JSON values before the worker resumes. A null value is a success. Raising `RetryableError` preserves earlier results in the same round. Other worker errors propagate. Exhaustion returns explicit missing IDs. The worker must yield finite output. A record cap can reject excess replies. Retrying work requires an idempotent worker or its own duplicate suppression. This is in-memory reconciliation and cannot prevent repeated side effects.

## Measurements and limits

~~~sh
python3 -B bench.py --jobs 4096 --seed 90210 --repeats 3 --index-jobs 1024
python3 -B bench.py --json
~~~

[bench.py](bench.py) rotates method order after one warmup. It reports median process CPU and wall times. Planning includes input validation, sorting, index setup and output construction. Data generation and independent output checks are outside the timer. `scan`, `sweep` and `auto` must return exactly the same assignments on every measured repetition. The best-fit and next-fit comparisons may use different batch counts. The separate dispatch index experiment always uses three timed repetitions after a warmup. Very large benchmark sizes also exercise quadratic baselines.

The measured planner times are local. Makespan and queue delay are simulated from synthetic jobs. Recovery counts refer to worker inputs under deterministic omissions. [The recorded run](sample.txt) includes cases where extra indexing costs more than scanning. Exact timing depends on the machine and current load.
