# Let simultaneous readers share the same work

A dashboard refreshes several panels. Each one needs the same inventory snapshot. The calls arrive independently, so combining them into a batch would require changing all the callers. [SingleFlight](../speedups/flight.py) lets them meet at the read itself. The first caller starts the load. Later callers with an equivalent key can wait for that result. By default a read after completion starts a new load. There is no time interval in which an old answer is automatically reused.

## Where the time went

The [benchmark](../benchmarks/flight.py) generates compressed blocks locally. Each request expands a block to 131,080 bytes and computes its SHA-256 digest in a worker thread. The requested result is an ordered list of 256 digests. Every version allows four active loads, uses the same input order and checks every answer against a digest calculated before compression. No network delays are involved.

With eight different blocks, the independent worker pool did 256 reads. The shared versions did eight. Launching the 256 callers together and letting them join reads in progress ran 7.29 times as fast as the worker pool. Submitting the complete batch to SingleFlight ran 20.51 times as fast. A dictionary grouped the entire batch before scheduling and achieved 28.00 times the baseline speed. This last solution is both simple and effective when all the keys are already available.

The 32-fold reduction in loads did not turn into a 32-fold reduction in elapsed time. Joining tasks, waking waiters and restoring order all cost something. There is also less work left to overlap when only a few distinct loads remain. With 64 distinct keys the corresponding ratios were 2.76 for simultaneous calls, 3.52 for the batch API and 2.86 for the dictionary. With 256 unique requests the plain worker pool beat both sharing methods. SingleFlight reached 0.68 times the baseline speed for independent callers and 0.81 for a batch.

## What makes two reads equivalent

The key is a promise that every caller can safely use the same returned object. Include the data version, access scope and any formatting choices that affect the answer. A document name alone can accidentally mix two accounts. A filename alone can also hide two different snapshots if the file changes during the read. Return immutable data. Do not use the pool to combine writes, record an event once per caller or consume entries from a queue.

One caller can leave without taking the result away from everyone else. When the last waiter leaves, the pool requests cancellation of the underlying task. A thread already executing a blocking function may still finish. An error reaches all waiting callers and a later attempt may try again. Invalidation detaches the old task, so its original callers can finish while a new reader gets a fresh result. An optional bounded cache keeps successful results for a specified lifetime after completion.

## Choosing a method

For a known list of cheap independent inputs, begin with a loop. For an expensive batch of repeated reads, try grouping keys with a dictionary before adding machinery. When independent requests regularly overlap, compare a shared pool with your usual concurrency limit. Vary arrival times as well as key counts. Spacing the same eight requests far enough apart can eliminate all opportunities to share a live read. A positive cache lifetime changes the freshness contract and should be a separate experiment.

## Reproduction

From the checkout run `python3 -B benchmarks/flight.py`. The script warms each method and shuffles execution order over five measured rounds. The [recorded results](../benchmarks/flight.json) show the machine, timings and exact work counts. The [usage guide](../docs/flight.md) covers scope and lifetime. The [tests](../tests/test_flight.py) exercise cancellation, shared failures, equality, key collisions, eviction, stale results and concurrency limits without requiring a timing win.
