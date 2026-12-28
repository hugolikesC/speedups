# Keeping the first match correct after a point edit

A monitor flags the first pair of adjacent readings that differ by more than eight units. Given 10, 12, 15, 26 and 27, it reports index 2, counting from zero. Replacing 27 with 40 creates a second jump. The answer stays at 2. Replacing 26 with 19 then moves the first jump to 3. The monitor can resume at 2 because neither edited reading belongs to a pair starting at 0 or 1.

## What the answer proves

A first match certifies that every earlier candidate failed. A miss certifies that every candidate failed. After an initial search, `experiment.py` stores this evidence in one index. It accepts one assignment at a time and returns the initial answer followed by every updated answer in order, including repeats.

Each candidate must depend only on a fixed number of consecutive cells and a fixed search rule. The predicate must be deterministic, free of side effects and independent of the bounds passed to the search. The loop must see every change. Insertions and deletions can shift indices. A record separator whose meaning depends on quotation marks earlier in the file violates locality.

For a window of width w, a write at index i can affect only windows starting between i − w + 1 and i, inclusive. Ignore starts outside the valid range.

* If the write follows the entire first match, return its index.
* If it precedes that match or there was no match, check only the affected starts. Keep the previous answer if none succeeds.
* If it touches the match, search from the earliest affected start through the remaining data. This includes overlapping matches and any later replacement.

Each edit needs at most one search. A local check covers at most w starts. Losing a match near the beginning can still require a full scan. For a single integer cell, compare the new value with the target. A new match wins if it comes first. Overwriting the first match with a different value requires a scan from the next cell.

## What the checks counted

The baseline searches from the beginning after every write. These checks kept repair enabled. Both implementations first examined 4,095 adjacent pairs in a buffer of 4,096 readings. Across 256 subsequent writes that created no jumps, the baseline tested 1,048,320 pairs. The repair loop tested 511 pairs in 256 bounded searches. It also made 768 comparisons and 512 index additions or subtractions outside the finder. The two methods agreed on every index and on the final buffers.

In a second run, the first write created a persistent jump at index zero. Both loops tested 256 pairs over 256 writes. Repair added 1,023 comparisons and 512 index operations. These counts describe particular inputs. A native byte search can examine many positions together, so even a large reduction in logical search range says little about the cost of a call. The original method can select direct scans for small inputs or an initial match near the start. This choice lasts for the whole batch and can miss a change in the workload.

## Indexing the prefix on demand

The version in `trial.py` reserves one byte per candidate and pauses a forward search at the first match. Flags are exact for every start reached so far. Writes update only affected flags in that prefix. When it contains no match, the search resumes on the current data. It sees edits to previously unseen windows.

Three programs apply this rule to ranked carrier offers with price and capacity limits, consecutive room bookings with a changeover requirement, and rolling three-day production quotas. The adverse case repeatedly revises the start of a short plan. One quota test can settle the answer even when an edit affects three flags.

Each start incurs one discovery test if reached and at most one retest per subsequent edit that touches it. Searching the flags can still cover the whole prefix. An initial miss forces discovery of every start and leaves the full maintenance cost plus the bookkeeping for the paused search.
