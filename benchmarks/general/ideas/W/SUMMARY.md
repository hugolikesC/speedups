# Invalidating cached results with two byte lookups per write

Suppose a balance report reads record 7, follows its link to 23 and finds that the next record, 81, is missing. Inserting 81 can change the answer. A cache that records only successful reads would miss that change. Recording all three lookups lets the cache check writes as they arrive and reuse the report without walking the chain again.

## Recording dependencies

The cache in `experiment.py` holds four results. The starting key modulo four selects a slot. A hit requires the exact starting key and a live bit for the result. The first miss runs the computation directly. A second miss for the same candidate in that slot runs it again and records its reads. If two consecutive fills for a key each lose validity before a hit, the cache computes the next six misses for that key directly before trying again.

Each fill sets one of eight bits in a live mask. Two banks of 512 bytes start at zero. For each lookup, the lowest nine bits of the address select a byte in the first bank. The next nine index the second. The reader sets the fill's bit in both bytes, even on a missing key.

While any result is live, a write looks up the same two bytes and clears every bit they share from the live mask. One write can invalidate several results. Different keys can also set the two marks independently and cause a needless miss. When the cache runs out of fresh bits, it clears retired bits from all 1,024 bytes and from the four slot records before reuse. Otherwise an old result could become live again. The sweep uses a 256-byte translation table and a second copy of the banks.

## When reuse is safe

The computation must be deterministic, return normally and have no side effects. Its only inputs are its starting key and the values it reads through the cache. Keys are nonnegative machine integers. Values and results are immutable. Requests and writes run sequentially without reentry. Report every possible change before the next request, including deletions, reused addresses and both ends of a move.

A live bit guarantees that no recorded address changed. The first lookup gives the same answer, so execution takes the same branch and makes the same next lookup. This reasoning covers the entire computation. Hidden settings or unreported inserts break the guarantee. If the store supplies only snapshots, include the work of finding changes or discard the cache.

## What the replay showed

The replay followed up to 160 parent links in a store of 65,536 records. It compared complete replies in request order. In one run, 128 writes moved 64 unrelated records. Across 256 requests, direct evaluation made 40,960 store reads. The cache made 1,280 reads with 248 hits. Its four fills recorded 640 lookups, each updating two bytes. Of the 128 write notifications, 124 probed the banks.

An alternative that kept exact sets of addresses also made 1,280 reads. It held up to 640 dependency entries and tested set membership 496 times. Scattering the unrelated writes across different addresses left the exact sets at 1,280 reads. The mask cache then recorded 167 hits in 256 requests, with 14,240 reads and six sweeps. In a deliberate collision case the cache had no hits in 256 requests and matched all 40,960 direct reads while adding tracking work.

These counts depend on the workload. If a result marks every bucket in both banks, any write invalidates it. For caching to pay off, the work saved on repeated requests must cover tracing reads, processing writes and recycling bits.

## Other applications

The programs in `trial.py` refresh a fixed panel after each edit. One prices shopping carts, one follows bus connections for a limited number of stops and one blends grayscale layers in order until a pixel is opaque. Each maps an address directly to a bit mask of output positions that read it. Old marks can cause extra work until a full rebuild. The adverse case changes a shared front layer that every pixel reads.
