# Retaining useful keys through a scan

The processor chooses between evaluating callbacks directly and looking
up final values by input key. Its main policy is to keep the first
admitted keys through brief periods of low reuse. A miss can share a
result with later duplicates in its frame without evicting a key that
will be useful on the next scan.

## Decision rule

Sample up to eight adjacent positions at the start, middle and end.
Use the whole frame for 24 items or fewer. If at least a quarter of
sample positions repeat, the direct path groups identical keys for that
frame. If at least a quarter of distinct sampled keys are resident,
try the persistent table. After two promising frames ending in a
miss-free pass, the next request can try the table without sampling.

Count actual hits on a memoized pass by subtracting the growth in the
table from the number of lookups. This works because each new key
inserts once and eviction waits until the pass ends. It counts reuse
within the frame too. The post table uses the same accounting. A post
hit fraction of at least half enables post sharing on direct scans.

While filling a cold table, plain scans can admit results in bulk.
Watched scans record reads for admitted keys. A large, apparently novel
watched scan can fill the vacant slots from a prefix and switch to direct
calls for the rest. New entries beyond capacity leave in reverse insertion
order. Large temporary expansions are discarded by rebuilding the bounded
prefix.

Keep a count of consecutive unproductive frames and charge one unit for
each direct position or memo miss. A predicted overlap with at least a
quarter actual hits cancels this debt, as does exact ordered reuse.
After one capacity of debt stop speculative filling. After at least
three unproductive frames and three capacities of debt, a further
low-overlap sample starts fresh. These thresholds are heuristics.

For example, repeat 97 different keys in the same order at capacity 96
with no edits. After the first pass the first 96 answers remain available.
Each subsequent pass evaluates just the last source key. Immediate
least-recently-used eviction would lose all 97 on each pass. Even a
disjoint scan between these passes leaves the first 96 available.
A useful general policy is to separate temporary duplicate elimination
from admission across frames and measure misses before retiring entries.

## Correctness

Each watched entry records every field it read. Changing any recorded
value removes the entry from the table and all its reverse lists.
A retained entry sees the same answer to its first read, then by
determinism the same next read and value, through completion. A branch
change rebuilds the dependencies even if the final value stays equal.
All changes take effect before callbacks run. Posts depend only on their
integer input. Zero capacity uses only frame-local sharing.

One ordered reply can be kept when its entire key set is resident and
its length fits. It is dropped on any source invalidation or restart.
Exact tuple equality includes order and duplicate positions. Ranking
uses the first maximum for one winner, stable heap selection for small
k and stable descending sorting otherwise. All three preserve the
earliest position on ties.

## Costs and limits

For n items, expected mapping work is linear in n plus callback costs,
field reads, replacements and removed dependency links under ordinary
hashing assumptions. A restart can release the whole index. With C slots
and F fields, persistent storage is O(F + C + CF) references including
the reverse index. A frame can add O(n) temporary entries. Ranking adds
O(n) work for a single winner, O(n log k) for heap selection or
O(n log n) for sorting. Integer sizes affect hashing and comparisons.

Short phases may end before the policy adapts. Samples can miss reuse
or favour unrepresentative clusters. A few recurring keys can keep
less useful residents alive. Frequent field changes can make tracking
more costly than direct evaluation. Run `python3 -B check.py` for
differential checks, including fragmented scans, alternating sets,
changing dependencies, saved replies and capacities around a period.
