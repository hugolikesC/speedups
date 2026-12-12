# Standalone experiments

Each folder includes its own implementation, correctness checks, workload generator and benchmark. Use these from a source checkout. They are independent of the installable package.

| Lab | What it accelerates | Default run |
|---|---|---|
| [aggregates](aggregates/README.md) | Incremental ordered folds over batches of point updates | Python 3.10+ |
| [arithmetic](arithmetic/README.md) | Bounded multiplication, integer comparisons, ranking and modular arithmetic | Python 3.10+, optional C11 and GMP |
| [bulk](bulk/README.md) | Bit-parallel filters, thresholds and weighted totals for changing queries | Python 3.10+, optional C++ |
| [byte_scan](byte_scan/README.md) | Sparse record indexing and tail reads on large files | Python 3.9+ on POSIX, optional C11 |
| [cascade](cascade/README.md) | Exact filters, projections and aggregates on dictionary rows | Python 3.10+ |
| [certificates](certificates/README.md) | Exact matrix and rational decisions with arithmetic bounds | Python 3.10+ |
| [clock](clock/README.md) | Repeated modular counter updates and ordered phase schedules | Python, optional C++17 |
| [concurrency](concurrency/README.md) | Bounded asynchronous I/O with fair admission and backoff | Python 3.10+ |
| [connectivity](connectivity/README.md) | Path cost thresholds and bottlenecks across a fixed weighted graph | Python 3.9+ |
| [delta](delta/README.md) | Exact versioned log updates and binary document patches | Python 3.10+ |
| [dependencies](dependencies/README.md) | Async pipelines that start a job when its own inputs are ready | Python 3.10+ |
| [documents](documents/README.md) | Reusing computations across edited UTF-8 files | Python 3.10+ with SQLite |
| [edit_search](edit_search/README.md) | Exact edit-distance lookup in catalogs and spelling dictionaries | 64-bit POSIX, Python 3.9+, C++17 |
| [evaluation](evaluation/README.md) | Incremental scores, ranked measures and text comparisons | Python 3.10+ |
| [gate](gate/README.md) | Choosing when to try a shortcut that can certify its answer | Python 3.10+ |
| [grammar](grammar/README.md) | Lossless compression, indexed reads and search over repeated byte records | Python 3.10+ |
| [history](history/README.md) | Pure checks on changing Git trees and repeated blobs | Python 3.10+, optional local Git history |
| [image_windows](image_windows/README.md) | Sliding rectangular minimum and maximum on images and grids | Python 3.9+, optional C99 |
| [means](means/README.md) | Memory-constrained arithmetic–geometric mean with resumption | 64-bit POSIX, Python 3.9+, C11 and GMP 6.2+ |
| [native_batch](native_batch/README.md) | Native calls with optional dictionary reuse | GIL-enabled CPython 3.10–3.15 on POSIX and C11 |
| [orbits](orbits/README.md) | Iterated integer maps and summaries of packed bit sequences | Python 3.9+ |
| [portfolio](portfolio/README.md) | Selecting an implementation as request sizes change | Python 3.10+ |
| [range_native](range_native/README.md) | Batched rank selection on signed 64-bit observations | Python 3.9+, C++17 on macOS or Linux |
| [ranked_search](ranked_search/README.md) | An existence query across overlapping priority orders | Python 3.10+ |
| [records](records/README.md) | Searching, hashing and storing records with shared prefixes | Python 3.10+ |
| [replay](replay/README.md) | Reusing unchanged steps in local data pipelines | Python 3.10+ |
| [retrieval](retrieval/README.md) | Local BM25 text search with exact ranking and score checks | Python 3.10+, optional C++ |
| [scheduling](scheduling/README.md) | Offline packing, quota-aware scheduling and result recovery | Python 3.10+ |
| [shared_search](shared_search/README.md) | Searching from both ends without repeating work | Python 3.9+ |
| [streaming](streaming/README.md) | Chunked SSE, log and JSON Lines parsing with incremental aggregates | Python 3.10+, optional C11 |
| [structured](structured/README.md) | Lossless JSON compaction and selective table reads | Python 3.10+ |
| [tape](tape/README.md) | Fast-forwarding deterministic binary read/write programs | Python 3.10+ and C++17 with 128-bit integers |
| [threadmap](threadmap/README.md) | Choosing when to use threads for independent batches | Python 3.10+ |
| [tools](tools/README.md) | Parallel function batches with dependency tracking and exact reuse | Python 3.10+ |
| [validation](validation/README.md) | Reuse validation work on repeated JSON records and sliding arrays | Python 3.10+ |
| [vectors](vectors/README.md) | Exact ordered top-k search on dense, sparse and integer data | Python 3.10+, optional C11 |

The [independent tests](CHALLENGES.md) put a subset of these methods through additional workloads and document where shortcuts lose.

From the repository root, run a single experiment or omit its name to run all of them.

~~~sh
python3 -B tools/labs.py list
python3 -B tools/labs.py check --portable
python3 -B tools/labs.py check clock
python3 -B tools/labs.py bench clock
python3 -B tools/labs.py challenge --portable
~~~

Add `--portable` to omit labs that require a native compiler or native development libraries. A run with no filters includes these labs. Check their individual prerequisites in the table before starting.

The runner uses a separate process per experiment. The [catalog](catalog.json) records its options. The runner favors short checks and benchmarks when available. Each lab guide describes the complete measurements and any native dependencies. Run those longer experiments on an otherwise idle machine when comparing timings.

A lab may measure construction, warm queries, bytes stored, calls avoided or a simulated schedule. Compare times only for the same task and output. A shorter schedule in a simulator is a prediction. Only measured wall time reflects how long a particular machine took to finish.
