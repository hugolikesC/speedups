# Sparse jumps under competing schedules

**This is a niche optimization.** Exact rank and select transfer to level
rewards, but the earlier two-bound shortcut can repeatedly scan mostly idle
players. Grouping identical schedules helped on shared ladders. It added
work on distinct ladders, and dense rewards favored a direct pass.

## Transfer to a cooperative game's level rewards

A row awards a batch of experience points to every active player. Players
use different ladders. On a ladder of positive integer scale s, level j costs
s × j × (j + 1) / 2 cumulative points. Emit each newly reached level in
roster order, then increasing level order within each player. Only after
those rewards does the row read, bind, drop or rename one player. Bind
resets points and keeps an existing roster position. Move changes the key
and puts the player last. Unrelated reads and drops have no effect.

An event contains row, key, event tag and level. A successful read contains
row, key, read tag and the current points and level. The final ordered
state includes key, ladder, points and level. A batch can cross many levels.
Only the award schedule is optimized. Per-level effects must still run.

For points p, the exact rank is
`(isqrt(1 + 8 * (p // s)) - 1) // 2`. The integer square root avoids
rounding. Select is the cumulative cost formula above. The independent
reference walks the roster, adds the batch to each balance and tests
successive costs with integer multiplication. It uses neither inverse
ranking nor future thresholds.

## Competing implementations

* **Front** is the earlier method. It remembers one named minimum and a
  lower bound for the other keys. Reaching the second bound requests a full
  pass. Two consecutive requests activate 32 direct rows.
* **Heap** has one indexed node per active key, ordered by next cumulative
  threshold. New bindings insert a node. Removing a binding repairs the hole
  from the last leaf. A rename changes the owner in place. Each due root
  advances by one rank and select pair for the entire batch, then sifts down.
  No stale heap entries are retained.
* **Shared heap** groups equal immutable ladders bound at the same cumulative
  progress. One node holds their common rank and next threshold. A temporary
  dictionary admits additional matches only until the next positive award.
  After that, a new player cannot have the same starting progress. Removing
  the last member also removes its node. Singletons need no member dictionary.

The grouping test is exact because equal rules at equal origins see the same
nonnegative increments. A common next threshold alone is insufficient. At
three points, scales 1 and 3 both cross a level, yet the next awards come at
six and nine points. Sharing only by threshold would pay the wrong player.

Heap order is independent of roster order. Both heap modes collect one
range per due **player**, sort those ranges by the last insertion ticket
when necessary, then expand every reward. A rebind retains the old ticket.
Moving a player changes its roster position without changing its schedule.
Neither algorithm needs output history.

## What broke and what helped

Each stream peaks and finishes at 24 players. Rows include setup. All three
methods matched the entire independent sequence, including successful reads,
and the ordered final state. The columns count operations, with no elapsed
time implied.

| Family, seed | Rows | Rewards + reads | Direct visits | Front visits | Front ranks | Heap ranks | Shared ranks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Squads, 17 | 3,144 | 871 + 69 | 75,132 | 6,408 | 3,887 | 871 | 151 |
| Squads, 83 | 3,144 | 894 + 69 | 75,132 | 8,760 | 6,176 | 894 | 155 |
| Duel, 17 | 423 | 410 + 9 | 9,852 | 4,999 | 630 | 410 | 410 |
| Duel, 83 | 423 | 412 + 9 | 9,852 | 4,999 | 653 | 411 | 411 |
| Dense, 17 | 120 | 2,413 + 2 | 2,580 | 2,304 | 2,304 | 2,304 | 2,304 |
| Dense, 83 | 120 | 2,413 + 2 | 2,580 | 2,304 | 2,304 | 2,304 | 2,304 |

**Squads.** Three ladders are interleaved across the initial roster. Over
3,072 award rows most keys are fresh misses. There are 100 renames and
six waves replacing four bindings apiece. Seed 17 gives the following ledger.
Both heaps pay 3,292 roster map operations and stage the same 871 player
ranges. Moving a node into a heap position writes both the array entry and
the node index. Root tests and comparison counts include unsuccessful tests.

| Seed 17 work | Heap | Shared heap |
|---|---:|---:|
| Bind operations | 48 | 48 |
| Nodes created and initial select calls | 48 | 9 |
| Nodes removed | 24 | 5 |
| Peak heap entries | 24 | 5 |
| Root eligibility tests | 4,014 | 3,294 |
| Heap threshold comparisons | 6,238 | 387 |
| Indexed placements | 3,786 | 312 |
| Refresh select calls | 871 | 151 |
| Enrollment map operations | 0 | 57 |
| Enrollment entries cleared on progress | 0 | 8 |
| Member map inserts and removals | 0 | 272 |
| Roster sort comparisons | 1,702 | 773 |

The front used 3,244 roster map operations, 5,897 global bound tests, 3,336
local due tests, 48 bind and 911 refresh selects, 3,480 bound offers and 172
edit checks. Its 128 fallback rows explain much of the extra rank work. It
emitted directly in roster order. The heaps paid for sorting and temporarily
held up to 24 ranges. The extra dictionaries mean fewer heap entries alone
cannot establish a reduction in memory bytes.

**Duel.** The generator chooses batches ending at successive thresholds of
two players while the other 22 remain far from a reward. The methods see
only current rows. Seed 17 forces 190 ordinary full passes, 199 singletons
and ten eager rows. The heap uses 832 root tests, 1,643 threshold comparisons,
824 placements and 11 sort comparisons. No ladders match. Sharing adds
48 enrollment operations and clears 24 entries without saving a rank call.

**Dense.** Distinct scales and increasing batches give every player a reward
on every award row. For seed 17 the heap makes 17,172 threshold comparisons,
11,015 placements and 7,491 sort comparisons. The front switches to 93
eager rows. Direct traversal performs 2,580 visits plus one successful
threshold test per reward, already in order. This is a poor heap workload.

## Limits and replay

For A live players, G distinct live schedules, U due schedules in a row,
P rewarded players and E rewards, shared heap processing costs
O(1 + U log(G + 1) + P log(P + 1) + E), plus enrollment clearing and up to
two heap edits on a bind. Each cleared entry was inserted by a previous
bind. Expected map operations are constant cost with ordinary hashing.
Working storage is O(A + G) including ordering scratch. Integer arithmetic,
rule equality and sink costs depend on inputs. Counts do not model allocator
costs. The test harness retains replies for comparison.

Sharing pays when avoided rank, select and queue repairs justify the extra
rule lookups and membership edits. If every binding starts at a different
progress value, ordinary heap mode avoids that discovery cost. For known
dense output, the roster pass avoids heap repair and sorting. These choices
do not require knowing the next row. Distinct per-player multipliers,
unannounced identity changes or ordering by the exact sub-batch instant
would need a different contract.

Run `python3 -B independent.py` for both heaps and the direct oracle.
Pass the directory containing the original `experiment.py` as the sole
argument to include the earlier front. The script checks both seeds, 482
mixed-operation prefixes, a tie with divergent future levels, all six
streams and saved replies after later runs. It uses Python 3.10+.
