# How much reuse fits in a bounded cache?

Imagine an editor that shows the destination of an import. The line containing the import can stay the same while its target moves down a page. Caching just the calling file gives the wrong answer. Recomputing every destination on every revision works, but repeats a lot of parsing.

The [TrackedMap interface](../docs/tracked.md) gives a calculation a request ID and a way to read the current data. The mapper records every distinct field it reads. It knows which earlier answers to discard after each edit. A fresh computation can read a completely different set of fields. Two requests that depend on a common file will both be retired if the file changes.

The caller must send every edit. Reads of a missing field matter too. A customer might use the default price until a local override appears. A missing override that becomes present invalidates the old price, even when the two prices happen to agree. The next change to the default may then be irrelevant. This is why checking only whether an output changed cannot establish that its dependencies stayed the same.

## Two limits

A cache can grow in two directions. A stream of unique IDs creates many answers. A single request can also read thousands of fields. The package defaults to 4,096 answers and 65,536 links. If either limit would be exceeded, it first retires the least recently used entries. A request whose links cannot fit on their own runs to completion without displacing the other entries. Zero entries disables admission.

The implementation keeps a dense list of readers for each field. Each cached result remembers its position in every list it joined. Removing it leaves a hole. The last reader fills that hole and its stored position is updated. The next removal can still find the correct slot. This saves a scan of all readers when one answer is retired. A popular field can still invalidate the entire cache.

These limits count records. They do not cap the bytes in an answer, a field name or the underlying data. The mapper must also store the current snapshot. The application owns any result lists that it keeps.

## A cold comparison

We made a [separate measurement](../benchmarks/changes/package/README.md) of the installable code against direct evaluation, clearing the cache on every change, checking previous reads and an index without capacity limits. A sixth method used the package with 64 entries and 256 links. The limits were chosen before measuring this comparison. The application streams were already familiar.

On CPython 3.15.3, across two seeds of twelve streams, the default cache served 47,739 hits and made 37,207 evaluations. It never ran out of room. The smaller cache made 76,628 evaluations and evicted 55,538 answers. Its summed median time was 222.25 ms against 112.30 ms at the default limits. Running every request directly took just 61.32 ms. Skipping a cheap operation can cost more than doing it.

On one service dashboard the default mapper cut 3.72 ms to 1.03 ms. On a queue display with frequent changes it raised 1.85 ms to 7.30 ms. In the editor example, calculating 280 import destinations across 37 revisions took 9.54 ms. The default mapper made 55 calls and took 2.34 ms. A simpler approach that checked previous reads on demand took 2.06 ms. On the accompanying link manifest the mapper lost to direct calculation.

## Make the comparison local

Start with a direct implementation and a representative edit log. Include quiet stretches, bursts of edits and any change in which requests are popular. Compare every answer and type. Then time the same sequence with tracking, starting with an empty cache. Watch the number of evictions and the number of requests that cannot fit. High hit rates deserve a second look if the skipped calls were unusually cheap.

The [recorded results](../benchmarks/changes/package/RESULTS.md) link every timed round, the calls saved and the cost of capacity pressure on three versions of Python.
