# When an edit leaves an ordered query unchanged

A job log reader alternates between looking for a start and a finish. Given starts for jobs 7 and 8 followed by a finish, it pairs job 7 with the finish and skips job 8. Inserting a start for job 9 between those starts leaves the pair unchanged. Inserting the same record before job 7 changes the pair. To reuse the result, a cache needs to know what the reader was looking for at the edit position.

## Recording what could change the answer

The reader scans immutable records, each with a value and a tag with one set bit. Each request specifies a tag mask and reads up to and including the first match. The query can choose its next mask from earlier replies, stop early or finish on a failed request. It must be pure and deterministic and return an immutable answer. It can observe only matches and the end of input. Inserting a skipped row shifts later positions, so the query cannot report offsets.

On the first run, the cache records each mask and the position after its match. Each entry covers a gap of skipped rows followed by one selected row. A final entry ends one position beyond the input. It carries the mask of the failed request, or zero if the reader stopped early. This mask governs insertions at the end.

For each edit, locate the entry containing its start. The deletion must stay within the skipped part of that entry, and every inserted tag must miss its mask. Earlier requests then see the same records, so the reader asks for the same mask here. It reaches the same match or end condition. From that point the remaining input is identical. This proves the entire answer stays valid, including order and duplicates. A failed test triggers a fresh query even for an identical rewrite of a selected row.

## Accounting for shifts

A cache hit alters at most one gap length. A sparse binary indexed tree stores length corrections. Adding their prefix sum to an original endpoint gives its current position. Binary lifting finds the first corrected endpoint beyond the edit start. For m entries and h inserted tags inspected, validation costs O(log(m + 1) + h) with fixed-width masks and indices and average dictionary costs. An update touches O(log(m + 1)) cells.

The initial scan builds m entries. The cache holds one answer and at most m correction cells. Rebuilding discards the old index. Two consecutive failures suspend recording for six runs, starting with the second failure. Editing the underlying list can still move a linear number of rows on either path.

## Observed work

In `experiment.py`, the baseline reruns the query after every edit. Both methods initially read 512 job records, and the cache built 257 entries. The script scheduled twelve safe edits per invalidation by design. Over 78 edits, the cache reused 72 replies and read 3,072 records during queries. Direct replay read 39,984. Validation required 702 endpoint probes, 48 inserted tag checks and 248 correction writes. Each method shifted 18,736 list slots. The script compared complete replies.

With positions and tags chosen independently of the trace, only 13 of 96 job edits reused an answer. The cache read 43,049 rows during queries and replay read 49,758. On 48 identical rewrites of a selected plotter command, each method read 24,576 records. The cache also built 4,620 entries after setup. These counts depend on the edits. Reuse pays only when avoided scans and output construction outweigh index upkeep.

## Extending the idea

A document extractor can skip notes inside a section. A plotter can ignore comments between commands. For scans with bounded state and additive totals, `trial.py` saves the state at each byte boundary and repairs contributions until the states agree on an unchanged suffix. Its programs count unescaped commas outside quotes, audit finished kits and price consecutive high meter readings. The adverse case toggles quoting near the start of a long line, changing the interpretation of the entire suffix.
