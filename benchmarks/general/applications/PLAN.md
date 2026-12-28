# Application transfer for TopK and SnapshotReducer

## Lock before measuring

The study reserves 99 spreadsheet-style target codes A through CU. Odd positions are RANK (50 slots) and even positions SNAP (49). Each submitted `CODE/workload.py` supplies one named synthetic application and an independently implemented specialist. Authors receive the application contract before the package implementations. They use local deterministic data and visible check seeds 1 and 2. This is a test of new applications. The two seeds per application are repeated designs.

Freeze the driver, controls, report, package modules, previous choices and application sources together. Include missing slots explicitly. After that commitment, use paired seeds **4019287 and 7632953**. Freeze identities use source bytes and relative names only. Any occupied-slot change requires a different freeze. Record all applications once per interpreter, in code order.

## Input and answer contract

`cases(seed)` returns a plain dictionary of one entry. The stable name uses 1–60 ASCII letters, digits, spaces or hyphens. Each job must change with the seed. All inputs are immutable. Workloads provide no precomputed answers, auxiliary indexes, future edits at setup, global mutable state or persisted caches.

* **RANK** supplies `(initial, k, batches)`. Scores are plain integers in ±10¹². There are 256–8,192 initial positions, 1 to n winners and 4–64 batches, all plain tuples. A batch holds distinct IDs and replacement scores as plain integer pairs. Empty batches require a reply. Limit total updates to 60,000, n times batch count to 240,000 and k times batch count to 80,000. Each reply is a plain tuple of k integer IDs ordered by decreasing score and then increasing ID.
* **SNAP** supplies 4–64 complete plain byte strings, at most 131,072 bytes each and 80,000–1,600,000 bytes total. No edit locations. The application supplies pure `scan` and `merge`. Merging neighboring summaries in order must equal scanning the concatenation for any split, including empty fragments. Immutable results use plain integers up to 256 bits, booleans, None, ASCII strings, bytes and plain tuples to depth eight. Each representation fits 8,192 characters.

## Five implementations per family

| Role | RANK | SNAP |
|---|---|---|
| Direct | Sort all IDs stably by descending score after every batch | Whole scans each document once |
| Simple alternative | Heap uses heapq.nlargest over IDs in ascending order and reuses the last answer on empty batches | Positional reuses exact blocks at the same 4,096-byte offsets and remembers an identical whole reply |
| Previous selection | AP via make((initial, k)) | V via make(scan, merge) |
| Manual | Application special(initial, k) | Application special() |
| Package | TopK(initial, k) | SnapshotReducer(scan, merge) |

The only subsequent engine input is one `apply` argument at a time. Charge strict public input validation to **every** control, including Special. RANK controls call the package’s `_validate_initial(initial, k)` at construction, require a plain tuple on each request and call `_validate_updates(initial, batch)` for each nonempty batch. SNAP controls require exact bytes per request. The package performs its own checks. Any additional validation inside an application remains charged. Both package interfaces must remain checked.

## Procedure

Use regular GIL CPython 3.13 and 3.15 on the same arm64 Mac, GC enabled, with PYTHONHASHSEED=280173. Record one complete process per interpreter. A job gets one unscored warm pass and ten scored rows. For five labels, take cyclic shifts of `0 1 4 2 3` and their reversals. Shuffle labels and rows using a private PRNG seeded from the SHA-256 of the slot and seed name. Every method appears twice in each position. Every distinct ordered pair occurs twice consecutively within the scored rows.

Each pass builds a fresh instance. The first duration starts before construction and ends after the first complete stored answer. Full duration starts at the same point and includes all requests, all outputs and instance release. Retain every reply through the stop. Explicit generation-zero collection precedes the start. Imported code, payload generation, fresh input copies, reference checks and output disposal are outside. Normal interpreter and GC effects within the call remain. Releasing the engine drops its explicit references. Cyclic garbage may persist.

Before measurement, build the rank oracle using complete independent ordering by `(-score, ID)`. For snapshots use `scan` and test the split law on synthetic binary probes and selected actual documents, including empty sides, unaligned cuts and both triple associations. This is a finite consistency check. It cannot prove the law or detect an error shared by the specification and the implementations. Check every reply in full after release, including the earlier saved answers, exact types and order. No timed job can consume future requests through its constructor.

## Report

For each method and job, use the arithmetic mean of readings five and six in ascending order, separately for First and Full. Report paired ratios of reference median over package median, sums of medians, geometric means, strict wins, ties, losses and ranges. Give both individual controls and two hindsight comparisons. General takes the per-job minimum of Direct, Simple and Previous. All adds Special. Show each family separately and report how often the package beats each minimum on **all four** full comparisons of a given application. Use unrounded comparisons. No tuning or selecting implementations after measurement.

A failure invalidates the application for both interpreters and both seeds. Keep a diagnostic for the first failing stage and drop any partial times. Show missing, failing and cross-version disagreements explicitly. Reject malformed records or changed source identities. Findings describe these inputs on the tested machine. Short calls, process order and system activity can affect results.
