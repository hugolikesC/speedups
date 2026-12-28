# Repair only the parts of an ordered report that lose their support

A surveyor lowers two distant peaks and raises a third. Rebuilding the entire profile between the first and last correction can waste most of the work. First include the higher peak so the provisional curve covers every new sample. Then find which lowered peaks are still on that curve. Surviving vertices separate independent intervals to rescan.

The same design applies when the evidence for a report consists of shortest path equations, line capacities or sorted neighbors. Start with the conditions an edit can invalidate. Propagate only across a boundary whose evidence changed. A verified boundary lets the next unaffected region stand. Coalescing related changes before repairing them can also eliminate intermediate work.

## Interface and costs

`improved(payload)` accepts an operation, initial sequence and ordered batches of index and value pairs. Negative indices refer to the same fixed sequence. The last write to an index in a batch wins. The returned tuple contains the initial report and one immutable tuple per committed batch. Each call starts from scratch. The algorithm uses no future batches.

The original last-report validation, reverse Dijkstra, local reflow and warm sort provide the starting point. The independent alternative uses record highs, a linear ring solver, slack transfer and binary insertion. This implementation uses those ideas with different repair rules. Each rule needs its own correctness argument.

Let n be the row count and b the number of writes. Initial preparation takes linear work except for the priority sort, which costs O(n log n) in the worst case. Working storage is O(n) beyond inputs and returned history. Materializing a changed report costs at least its length in references. Keeping many versions can therefore cost O(n) space per revision. Bounds count integer operations, with ordinary dictionary and set costs. Very large integers make arithmetic more expensive.

For profiles and wrapping, batches larger than the greater of two and n divided by one plus its bit length use a fresh scan. Dispatch uses a minimum threshold of four and a warm sort above it. These crossover choices are heuristics.

## Upper profile

The inputs are integer heights at consecutive positions. A nonrecord before the first maximum lies on or below a chord from a previous high to that maximum. The symmetric argument applies from the right. The initial scan keeps the two outside ends of a plateau. A stack removes middle points whenever slopes fail to decrease strictly.

A binary search checks each edit against the old chain. Even when aliases undo a provisional breach, only final heights enter the repair. A single lift removes adjacent vertices until both tangents restore strict concavity. Several lifts use the stack on old vertices and raised points. The resulting upper chain dominates all final samples, including every lowered point.

Every surviving vertex at its final height admits a supporting line strictly above the other sample positions. Lowering other points preserves that witness. Only consecutive runs of lowered vertices still on this chain need repair. Rescan each run through its surviving neighbors, using a sequence endpoint where necessary. The exposed intervals have disjoint interiors. Splicing their hulls preserves the unique minimal upper envelope.

With h old vertices, unchanged sparse updates need O(b log(h + 1)) checks. A single lift tests the vertices removed plus at most two surviving neighbors. Rebuilding coordinates and copying the result still cost linear work in the hull size. Multiple lifts add sorting and pruning. Drops add searches and a scan of just the exposed intervals. A fallen central support can expose the entire sequence.

## Ring travel

Each origin has nonnegative integer costs to offsets −1, +1 and −3 modulo n. Stop zero is the destination. On a cost change, recompute the minimum of cost plus successor label. If a label changes, schedule its incoming neighbors. Each checked origin must have a minimizing step to a lower label or directly to zero. Failure of that test triggers a fresh solve, as does exceeding the greater of one and floor(n / 16) label writes. Batches longer than n go straight to a solve.

At completion every edge inequality holds because every changed successor caused another check. Thus the labels bound every route from below. From an unchecked vertex follow an old shortest path until zero or a checked vertex. The untouched steps still attain their labels. Each checked vertex supplies strict descent or an exit. This constructs an attaining route even in the presence of zero-cost cycles. With w label writes, local repair examines at most b + 3w origins before success or fallback.

The fresh solver also repairs a small boundary. First omit the two express edges wrapping below zero and the final forward exit. Add stops in increasing order. When stop i enters, a simple path from an earlier stop through i must arrive from i − 1. Returning there would repeat a stop, so it must leave for i − 3. Any start at or below i − 3 already crossed that stop to reach i. Only i − 1 and i − 2 can improve. Check them immediately in that order. This handles interior forward detours during the scan.

A simple path using the last forward exit must go straight forward to it. Any backward step would require revisiting a stop. A descending scan thus adds this exit and stops at the first label already as good, since earlier forward inequalities hold.

For each missing express edge, offer its cost plus the previous distance at its destination as an extra exit from its origin. Solve again with these exits at stops one and two. Each pass permits one more wrap. A simple optimal path uses each wrapped edge at most once, so three passes suffice in total. Rings of size one or two are solved directly. This retains the independent solver's linear bound. Large propagations can pay both the local budget and a full solve.

## Greedy wrapping

Widths range from 1 to 72. Charge each word one extra column for a separator and give each line capacity 73. Update the spare capacity of its old line with every write. A growing word can overflow that line. A shrinking word can admit another word, or join the preceding line if it starts a line. Recheck only suspect lines against the final widths.

Each repair consumes whole old lines by their total charge. When a new break falls inside an old line, take a prefix from the left or subtract a suffix from the right. Positive charges make both searches identify the same longest fitting prefix. Carry the exact residual charge to the next line. At a shared break where the next word fails to fit, the next line starts in the original state. Skip to the next uncovered suspect.

For L old lines the sparse checks and suspect sorting cost O(b log(L + 1) + b log(b + 1)). Every old line contains at most 36 words. Repairs can reach the end, and splicing can copy whole line arrays. A single easy boundary move may cost less with direct slack transfer.

## Dispatch order

The integer key n times priority plus index encodes increasing priority and index even for negative priorities. Up to four edits use binary search, a neighbor check and a rotation or list move. For a larger sparse batch, coalesce aliases and find all deletions and insertion cuts in the old order before changing the keys. If every affected adjacency remains sorted, reuse the report.

Otherwise sort the events by cut. At a common cut insert in increasing new key order before deleting the old entry. Every unchanged key belongs on its original side of each insertion by binary search. Deleting old keys preserves these inequalities. Copy untouched slices once into the new order. This uses O(b log(n + 1) + n) work for a changed sparse batch. Event allocation and Python loops can lose to list moves on short arrays. Dense changes retain the warm sort's O(n log n + b) worst case.

## Reproducible examples and limits

Run `python3 -B check.py trial.py competitor.py` with Python 3.10 or later and the two source locations as arguments. The checks compare complete answers and nested types for all five methods against independent references. They cover seeds 1 and 2, small enumerated states, saved replies, prefixes, aliases, ties, zero cycles and changes that propagate across the whole report.

The following counts describe individual revisions in the edge cases. They exclude the common initial solve and are not elapsed times.

* On a 257-sample ridge with a vertex every eight positions, lowering positions 16 and 240 while lifting 128 exposes two 17-sample intervals. The record-high alternative rescans all 257 samples for mixed rises and falls. The repair also splices the lift and updates the vertex index.
* On a 128-stop ring, increasing the backward fare at 63 from one to two changes only label 63. The work list checks 63, 62, 64 and 66. The alternative invokes its full linear solver. Both materialize 128 output entries.
* For 720 unit words, four wide replacements immediately undone in the same batch give eight provisional changes. Each moves all 19 original interior breaks. A final check of one suspect line avoids all eight reflows. The original last-report validator also avoids reflow here.
* With 256 tied priorities, moving IDs 90 through 102 to priority −1 costs 5,304 logical suffix shifts under sequential removal and insertion. The batch repair searches for 26 cuts, sorts 26 events and assembles 243 unchanged and 13 moved IDs. Both produce a 256-entry tuple.

The examples isolate opportunities for saving work. They do not establish an overall performance advantage. A further application is incremental syntax highlighting. Store the lexer state entering each line, rescan from each edited line and stop when the next unchanged line receives its old state. That requires deterministic tokenization and a complete state including open strings or comments. An unmatched quote can invalidate the entire suffix.
