# Reusing a query result by tracking which cells it read

A billing screen shows one department’s subtotal. For 72 invoices, the query reads every department code and only the amounts on matching invoices. With 24 matches, a fresh calculation reads 96 cells. Correcting another department’s amount leaves the answer intact. Changing a department code could bring that amount into the subtotal, so the code itself is a dependency.

## Moving validation to writes

The cache holds one key and one immutable answer. Each recording gets a fresh token. Each read marks a bucket with that token. The cell index modulo 256 selects the bucket by default. Only a complete recording can produce a cache entry. A write checks its bucket before updating the cell. A matching token invalidates the entry, even if the new value equals the old one. A key change discards the entry.

A hit needs no validation scan. For the same key, a fresh run would repeat the first read. Its unchanged value forces the same next decision. Induction covers conditional reads, indirect addresses and termination. Bucket collisions can cause needless invalidation. Old marks can stay in place because the next recording uses a different token.

This argument requires a fixed array of integer cells, integer keys and one canonical nonnegative index per cell. Every write must pass through the cache. Queries must be pure, deterministic and terminating. They may read cells only through the supplied view and may never retain it. Calls run sequentially without reentry. Consumers may rely on answer values only.

## Paying for discovery

Credit starts at zero. Each query earns credits equal to a lower bound on its direct read count. The balance cannot exceed 512. Billing can derive the exact count from the number of matches. A hit earns the same credit because the read path would repeat. Each recording start, bucket mark, overflow and write probe costs four credits.

Recording requires a repeated key, a previous estimate of at least eight reads and enough credit for that estimate plus startup and a possible overflow. With 96 reads and no edits, five direct calls fund recording on the sixth. The seventh can hit. If reads exceed the funded limit, the query finishes without caching. A write that cannot pay for a probe discards the entry.

From a cold start, charged events total at most one quarter of the direct read count. Across any later interval, the starting balance adds at most 128 events. Overestimating reads breaks this guarantee. Key checks, credit updates, read estimates and testing whether a cache entry exists cost extra. Both methods copy the input once. The cache keeps up to 256 dictionary entries.

## Observations and limits

In `experiment.py`, billing, booking and indexed graphics each received 120 queries with a write before each one. The middle 40 requests changed relevant amounts, varied group sizes or switched image pages. All three streams had zero hits in this phase. Across all 360 requests, direct execution made 26,700 cell reads. Caching cut that count to 10,476 and skipped 217 computations. It paid for 16 recording starts, 1,408 marks and 230 write probes. These counts describe synthetic inputs. The extra bookkeeping can outweigh the reads avoided.

In a separate billing stream, every correction changed a dependency. All 6,144 direct reads remained across 64 queries, with 1,440 extra marks. An unrelated amount sharing a bucket produced the same failure. The default budget cannot capture more than 126 reads.

## Several results at once

The programs in `trial.py` give each cell a bit mask of display rows that read it. They track parcel arrivals after rerouting, caption line breaks after word widths change and the earliest consecutive booking slots after capacity edits. The adverse case repeatedly changes a brand word shared by most captions. When a change marks more than half the rows, the display redraws directly until another cell changes, then rebuilds the index.
