# Bounded replay for overlapping historical reads

A read at cut 20 sees rows 0 through 19. Suppose a tile was painted in two halves at rows 18 and 19. A read at 20 can ignore every earlier row. A read at 19 still needs the old second half. Keeping a separate record of missing bytes for each observation allows both answers to be recovered in the same scan.

## What is shared

The shared reverse scan in `optimized` skips gaps when no slot needs a value. The independent `competitor` links reads of the same slot and stops early on six distinct menu commands. This implementation uses both ideas. It adds coverage tracking for partial overwrites, compression of monotone changes and a bounded way to finish long dependency chains without restarting the batch.

Group read indices by cut. Sort the distinct cuts, or enumerate the cut range when it is dense. Visit them latest first. Each read opens a segment linked to the next later unresolved read of its slot. Its output cell temporarily holds the effects needed between the preceding observation or base and this read. Only the oldest open segment of a slot collects edits.

An assignment supplies an exact base. An effect that determines the whole value independently of prior state can also close a chain. Walk the links from oldest to newest, applying each segment and saving its immutable result at the original index. Tied reads of one slot have empty intervening segments. The initial value supplies any missing base at cut zero.

## What can be discarded

* For a 64-byte tile, a bit marks each byte still needed. Drop a patch if newer writes in this segment cover it completely. Each retained patch clears at least one bit, so at most 64 survive. Replay whole patches in chronological order. Later writes restore every overlapping byte. When no bits remain, even an arbitrary initial tile gives the same answer.
* For a menu, collect the six newest distinct commands in descending recency, as in the rival. An older menu can supply only commands missing from this list. Six distinct commands leave no space for older ones.
* For a garage with valid occupancy between zero and capacity, consecutive arrivals overflow by exactly the excess of their total plus starting occupancy over capacity, floored at zero. Consecutive departures clamp once at zero and cause no refusals. Combine each run within one segment. Starting at four of five spaces, adding four then removing three leaves two occupied and three refused. Applying the net change would lose the refusals. A full garage still depends on earlier refusal counts.

## A bounded handoff

Reserve B = 4Q + 64 live garage runs for Q reads. Closing a chain releases its runs. When the budget fills at row p, that row is already saved. The open chains need the states at cut p. All unprocessed reads have cuts at or before p.

For a short remaining prefix of at most B rows, replay it forward. Otherwise search backward from p for the nearest boundary where every required slot has encountered an assignment. Add demands from earlier reads encountered during that search. An assignment clears a demand, and an even earlier read can open it again. If any demand survives to zero, use the initial states.

Replay just this block forward, answering its reads and supplying the saved chains with their bases at p. A nonzero left boundary is safe because every value needed inside the block has a preceding assignment there. A read exactly at the left boundary can remain for the next reverse scan. No saved suffix row is fetched again. This also allows separate bursts of activity to be handled independently.

## Bounds and tradeoffs

Let W count distinct rows in the union of intervals from each read's latest explicit assignment, inclusive, to its cut, exclusive. Use row zero when no assignment exists. Reverse scans touch only that union. Tiles and menus fetch at most W rows. A garage boundary search can revisit its block once in forward order. The short-prefix shortcut can include irrelevant rows, but its at most B fetches are covered by B distinct suffix rows already saved as runs. These charges involve disjoint blocks. Garage fetches total at most 2W, and each row is fetched at most twice.

For C distinct cuts spanning S integer positions, expected work is O(Q + min(C log(C+1), S) + W) with ordinary dictionary hashing and bounded state and arithmetic costs. This includes grouping, scanning, resolving links and constructing replies. Auxiliary storage is O(Q) references. Large integer sums can require extra bits. Each call starts empty. There is no persistent index.

The rival sorts all Q reads and can retain an edit for every relevant tile or garage row. It can win on short histories where masks and grouping add overhead, or on long alternating garage traffic where one backward scan with extra memory suffices. The original bounded method can restart its scan. Direct and per-slot searches can be cheaper on isolated queries. No elapsed-time comparison follows from row counts.

## Checks

Run `check.py` with the original module and the rival module as its two arguments. It compares full ordered replies and nested types against a chronological oracle on both visible seeds, exhaustive four-row histories and additional boundary cases. A separate tuple subclass counts integer row fetches, including repeated fetches. The following counts are per complete job.

| Synthetic job | direct | strong | optimized | competitor | improved |
|---|---:|---:|---:|---:|---:|
| 1,024 old writes then eight disjoint patches covering the tile | 1,032 | 1,032 | 1,032 | 1,032 | 8 |
| 1,024 unrelated rows then a reset and 68 alternating changes | 1,093 | 1,093 | 1,093 | 69 | 70 |
| 1,024 alternating changes without a reset | 1,024 | 1,024 | 1,024 | 1,024 | 1,980 |
| 1,024 arrivals with an additional read of an absent slot | 2,048 | 2,048 | 1,091 | 1,024 | 1,024 |
| 1,024 selections cycling through six commands | 1,024 | 1,024 | 1,024 | 6 | 6 |

All examples use a single final read except the two-read arrivals job. In the alternating case the method saves 68 rows and examines the remaining 956 twice. In the arrivals job it retains just one aggregate for the active slot, but still has to inspect the entire log.

## Transfer

A configuration audit can reconstruct old settings for many devices from a journal of field assignments. Track missing fields per requested revision. A complete set of writes supplies a base even if no event resets the device. For fields with more complex deterministic changes, retain their effects up to a budget and use the same boundary search. This requires immutable history, independent slots, known initial states and no observable side effects during replay. A change that copies another device's live settings would introduce a dependency the scan does not track.
