# Sharing simultaneous reads

A dashboard asks for the same immutable object in several widgets. Multiple workers request the same compressed block. A data pipeline fetches the same reference table for different jobs. All can share one running read if a matching key guarantees an interchangeable result.

## Define what counts as identical

The key uses Python dictionary equality. Include any tenant, permission scope, version, format, locale or setting that can change the response. For a file that changes during processing, use a snapshot or a version in the key. If a read depends on context local to a task, the first caller supplies that context to the loader. Make such inputs explicit.

Use this for idempotent reads. Independent random samples, writes, metered per-user events, streams and mutable cursors generally require distinct operations. Callers receive the same object. Return immutable data or make copies before editing.

## Choose a lifetime

* `get(key)` joins a running load for that key. The default TTL is zero. A later request after completion starts a new read.
* `get_many(keys)` treats the input as one finite batch. It performs at most one read per distinct key within the batch, even if the repetitions are far apart. It uses space proportional to the input size. For unbounded sources submit finite chunks or use `get` as work arrives.
* `SingleFlight(load, ttl=5, max_entries=128)` opts into retaining up to 128 completed values. The five seconds start at successful completion. The clock is monotonic and a cache hit refreshes recency only. Expired slots are reclaimed on access, eviction or clearing. The capacity counts objects, so large return values still need a memory budget.
* `invalidate(key)` retires a key immediately. Existing waiters can receive their original result, but it cannot overwrite a newer entry. `clear()` applies that rule to all keys.
* One pool belongs to one event loop. Use an async context manager, or call `await pool.aclose()` on shutdown. Keep the loader independent of its own pool to avoid dependency cycles.

Failures go to current waiters and are never cached. Cancelling one waiter leaves the others running. When the last waiter leaves, the pool requests cancellation of the loader. Underlying OS threads or remote operations may continue after local cancellation. A batch that fails cancels its own outstanding workers.

When the cache fills, an expired entry is removed before a live entry can be evicted. Successful hits change recency without extending the lifetime. The cached count may include expired slots until they are encountered or replaced.

## Interpret the measurements

The limit controls active loader calls across the pool. Use a bounded producer if millions of individual requests might otherwise be submitted at once. Cancelling a task cannot guarantee that an operation in an external process has stopped.

The [benchmark](../benchmarks/flight.py) compares four methods. The independent baseline has a fixed worker count. The grouped baseline collects unique keys first and sends those through the same pool of workers. The in-flight test launches a burst of callers. The batch test groups and loads with SingleFlight. Every method includes scheduling and order restoration. Each trial starts with an empty pool and no completed-result cache.

When keys are unique, sharing adds overhead. When processed results are cheap, even many duplicates can be faster to recalculate. Measure your own distribution with the same concurrency and output requirements.
