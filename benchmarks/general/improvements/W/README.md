# Resume a changing computation at its first expired read

A single batch contains a table, an ordered set of jobs and all the edits. Each job produces a result before the first edit and after every edit. The future writes in this interface tell us how long each table value will remain valid. That information can eliminate both subscriptions to stable keys and repeated work before a changed read.

The main technique combines offline scheduling, checkpointing and incremental evaluation. It applies directly to routes and ordinary layer composites. Cart totals and shared overlays use further algebraic shortcuts. The method requires a deterministic calculation with explicit, resumable state. For example, a text formatter could save the cursor, line number and accumulated width before reading a font metric. Given a batch of metric edits, the same rule would identify the first affected character and when to resume layout.

## One scheduled event per job

A forward pass tags each initial value and subsequent replacement with the index of its next different write. Untagged values are final. The pass records an edit's successor when it sees the next write to that address. Equal writes still get output frames. A missing value can carry a tag too, so later insertions are visible. Tags are private lists, distinct from the immutable input values.

During each job, save a checkpoint just before a read whose expiration is strictly earlier than every expiration seen so far. Link it to the previous checkpoint. Only the last checkpoint enters the event queue. For example, suppose four consecutive reads expire at edits 9, 4, 7 and 2. Save states before reads one, two and four. At edit 2, install the new value, resume at read four and retain the earlier checkpoints. Even if the new suffix never changes again, the state before read two will wake the job at edit 4.

This works because every read before the selected checkpoint lasts strictly beyond the scheduled edit. Until that edit the whole trace remains valid, including its branch decisions. When it arrives, the prefix still reaches the saved state. Executing the suffix against the current table therefore reproduces a fresh evaluation. The parent chain records exactly the successive minimum expirations for that prefix. Replacing the expired node with new suffix minima restores the invariant. Equal deadlines from repeated visits need only their first checkpoint. A job that happens to produce the same answer still updates its schedule.

The observed-read index and the rival's sparse route buckets can both revisit whole paths and retain obsolete entries. Scheduling avoids both effects. A route checkpoint holds the stop, hops remaining and elapsed minutes. When the hop budget exceeds the table size, a repeated stop also permits skipping whole cycles using their length and duration. All stops in a skipped cycle have already been observed. A pixel checkpoint holds the next layer position, remaining coverage and unrounded sum including the final rounding bias. Opaque layers can end the scan without inspecting anything behind them.

## Special cases

**Carts.** The rival maintains additive subtotals and missing-line counts. Here only products written in this batch receive buckets. Each bucket holds one summed quantity per cart. The missing count tracks distinct unavailable products, including those with zero net quantity. A price change adds its difference times the summed quantity, taking an absent price as zero. A presence change adjusts the missing count once. If an unedited product is absent, the cart can never succeed, so its earlier registrations can be removed.

**Shared overlays.** When every row begins with the same edited key and that key never reappears deeper, the rival's opacity factorization applies. A front opacity of a consumes exactly a of the initial 255 units. For a given a each tail can therefore cache its unrounded sum and final coverage. Adding the front gray times a before division preserves rounding. The implementation also retains complete frames by front sample until a relevant rear change. A rear edit repairs just the affected rows at the current opacity and marks those rows dirty for each other cached opacity. Fully opaque frames require no tail work. Every later use repairs its dirty rows before rendering. A second occurrence of the front key would break the independence of the tail and routes the panel through checkpoints instead.

## Costs and limits

Let E count edits, N count jobs and B count initial table entries. With ordinary dictionary operations, path setup takes O(B + E + N) work plus the initial scans. Each subsequent expiration costs the resumed scan and constant scheduling work. A checkpoint can be created only at a visited read. Live chains have at most one node per distinct changing address per job. The plan and queues take O(E + N) space beyond the table and chains. Cycle detection needs at most a table's worth of temporary entries. A changed frame copies N references. Identical path and cart frames can reuse a previous tuple. The returned history itself may occupy O(N(E + 1)) space.

Carts require a scan of the lines, with at most one extra prefix scan per permanently unavailable cart. After setup each effective price change visits the distinct registered carts for that product. Shared overlay detection can inspect and copy all tails. With P cached nonopaque opacities, their terms and dirty sets cost O(PN) space. A rear edit affecting R rows can require O(PR) marking work, plus rendering and a frame copy. Clearing the saved front samples costs the number of entries cleared. A later visit to each dirty opacity may require further tail work. Many distinct opacities and frequent broad changes can make this expensive.

## Checks and work counts

`check.py` accepts the original and rival Python modules in that order. It compares complete nested types and values across direct evaluation, the exact read sets, the observed-read index, the rival and this method. It also rechecks retained replies after intervening calls. The checks cover both example seeds, short exhaustive edit streams, missing values, repeated addresses, cycles, rounding and changes behind opaque fronts.

The table counts logical table reads from initial scans and subsequent evaluations. The whole-path budget gives an ideal index that revisits only jobs whose previous path contained the changed address. The suffix budget subtracts the prefix before the first occurrence of that address. Both count every cycle visit, even where arithmetic can skip some. These are calculated from the paths and exclude scheduling, allocation, arithmetic and output.

| Batch | Whole paths | Resumed suffixes |
| --- | --- | --- |
| Routes, seed 1 | 674 | 581 |
| Routes, seed 2 | 566 | 515 |
| Ordinary pixels, seed 1 | 409 | 384 |
| Ordinary pixels, seed 2 | 338 | 321 |
| Last stop edited 16 times on a 128-hop path | 2,176 | 144 |
| First stop edited 16 times on a 64-hop path | 1,088 | 1,088 |

In the last case another 128 edits touch unrelated keys. The calendar pays for them and saves no route reads. Short jobs and frequent changes near the start can favor simpler indexing. The technique also needs the complete batch in advance.

Two constructed checks isolate the specialized work. For 128 occurrences of one product in a cart, 16 price edits require 16 coefficient updates here and 2,048 line updates in the rival, after both read all 128 lines. For 16 pixels at fixed front opacity, a front gray change followed by 16 separate single-row rear edits requires 32 tail evaluations including initialization. Clearing all terms on each rear edit requires 272. Both still return all 18 ordered frames. These counts establish no elapsed-time advantage.
