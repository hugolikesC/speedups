# Sharing ordered reductions across phases of a cycle

At a fixed offset each incoming state determines one next state and one
contribution. Repeating the item therefore traces a path into a cycle.
States on the same cycle can share the cost of reducing complete laps if
they first travel to the **same anchor**. The order matters. Rotating a lap
could change its contribution even though the outgoing state is unchanged.

## Repetition

For S possible states, a new run of at least S steps walks until it reaches
a known route or revisits a state. The first repeated state anchors a new
cycle. The walk records one-step results at the original absolute offset.
A forward pass stores each prefix of the cycle. A backward pass prepends
edges to store each state's distance and ordered result up to the anchor.
A later route meeting any indexed state reuses that state's suffix.

If the run reaches its anchor, concatenate the incoming path, the required
number of full laps and the remaining prefix in that order. Every full lap
starts and ends at the anchor. This requires only associativity, the scan
split law and the supplied identity. If the anchor is unknown or too far
away, use lazy binary jumps from the actual incoming state. One-step results
are shared between both paths.

Complete laps use repeated squaring. Each cycle caches powers for individual
nonzero hexadecimal digits at their respective positions. It also keeps the
last product excluding the low digit, useful when nearby starting phases
change the lap count by one. After digit construction a 63-bit count needs
at most 15 joins between digits, plus up to two joins with the path and
prefix. A cold run of length N at least S costs O(S + log N) operations,
including discovery, assuming constant callback costs. Shorter cold runs
can require one step per visit.

## Ranges and edits

Small ranges and the first long miss scan directly. A later long miss
allocates a flat segment tree. It caches reached states per aligned node,
composing children left to right. A warm range uses logarithmically many
nodes and at most two partial scans. The first nonempty edit copies the
input tuple. Edits commit in order, discard affected repetition indexes,
clear exact range answers and retire changed leaf paths. Touching at least
half the blocks discards the tree. Only object identity skips a write.

Setup is constant before requests. For B blocks the tree uses O(B) slots
and up to O(BS) summaries. There are 256 exact range entries, at most 128
active repetition positions in insertion order, and up to 512 exact replies
per position. Each position has at most 63 jump levels per state, linear
route storage and at most 240 digit entries per cycle. All bounds count
entries. Large immutable contributions, eviction and rebuilding can be
expensive. Clearing drops all summaries and retains the current data.

## Checks

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later.
The comparison uses trusted valid inputs. It omits input validation and
reentry checks. The ordered reduction tracks length, sum and first moment
of offset-sensitive weights. All counts below include cold construction.

| Trace, cumulative requests | Reference joins | Candidate joins |
|---|---:|---:|
| 37-state cycle, first request | 2228 | 160 |
| Same cycle, 37 starting phases | 4426 | 289 |
| Replay all 37, 74 requests total | 6558 | 289 |
| Separate 64-state cycle, one lap | 63 | 125 |

The first trace uses counts starting at the maximum and decreasing by
17 per phase. Both engines read 37 items in total. The single-lap case
pays for suffixes it never reuses. Cycling twice through 129 positions
with count one also defeats the retention limit, giving 258 item reads
against 129. These counters exclude dictionary operations, allocation,
control flow and release costs. They do not predict elapsed time.
