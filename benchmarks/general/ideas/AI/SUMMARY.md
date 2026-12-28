# Watching one key while a bounded cache pauses

A layout engine can reuse a label's width wherever it places the label. A label 60 units wide ends at 70 when it starts at 10 and at 85 when it starts at 25. The engine sums character widths once and caches the result. It computes every endpoint in request order.

The same division of work lets a monitoring system reuse the sum and sum of squares of a calibration window for different readings. A purchasing system can reuse the cheapest unit quote across quantities if prices are fixed and there are no volume discounts.

## When reuse is exact

For fixed data and settings, an existing unsigned 32-bit ID must fully determine the reusable result. Preparation must always return a bounded immutable value, produce no side effects and give the same result for the same ID. Callers must care only about the value. Process requests sequentially without reentry. Discard the cache when data or settings change. Keeping an ID after changing a price could silently return a stale quote.

## When to pause lookups

Setup initializes 16 empty slots in eight buckets. The low three bits of an ID select a bucket. Each bucket holds two entries in insertion order. A lookup compares full IDs, so collisions can cause eviction but cannot produce a false match. An insertion allocates one pair, shifts the newer entry to the older slot and writes the new pair. A separate reference points to that pair without copying it.

The cache starts with four credits. An ordinary hit earns one credit up to four. A miss computes and inserts the result, spending one credit if available. A miss at zero pauses table lookups for up to 16 requests. During a pause, each request checks just the last inserted ID. A match reuses its value and resumes normal lookups at zero credits. Otherwise the request runs directly without insertion.

For any N consecutive requests, let H count all hits, including matches during pauses. At most H + 4 + ceil(N/17) insertions can occur. Each miss that spends a credit uses one of four initial credits or one earned from an ordinary hit. Each early match pays for one shortened pause. The remaining pauses each occupy 17 requests including the initiating miss, except possibly one cut short by the end of the interval.

## What the demonstration counted

In `experiment.py`, each application processed 1,536 requests in three equal phases. Four IDs recurred, 512 unrelated IDs followed, then six different IDs recurred. Every implementation returned the same ordered results. Direct evaluation made 1,536 preparations per application. Watching one ID during pauses required 4, 512 and 42 preparations in the respective phases, or 558 in total.

The same table with continuous lookups made 522 preparations, 2,629 slot reads and 1,044 slot writes. Watching used 1,488 slot reads and 88 slot writes, plus 520 comparisons during pauses. Pausing without watching required 104 preparations in the final phase. The 62 preparations saved there must justify the extra comparisons and renewed table activity. Cheap arithmetic or expensive ID construction can erase the benefit.

The watch can miss every repeat. After four distinct nonzero IDs, each of 30 groups began with a fresh ID followed by 16 copies of ID zero. Every copy of zero fell in a pause. All 514 requests required preparation. Continuous lookups required 37 preparations.

## Applying the idea to edited streams

In `trial.py`, the key combines the next block of up to 24 bytes with its incoming state. The value gives the outgoing state and the block's contribution. Different edit histories can share work once their states coincide. Here three streams without a hit trigger five direct passes. Three programs total customer waiting time, wrap words into lines and encode pixel runs. They carry unfinished work, the current column and the pending run respectively. Independent congested schedules challenge reuse because both the jobs and the backlog can differ across streams.
