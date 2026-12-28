# Reverse demand under edits

**Verdict.** A niche saving for expensive, partly overwritten computations
with explicit dependencies. In a fixture layout application, caching demanded
values in an unchanged prefix brought 3,944 calls with an undo log down to
1,274. The original reverse pass alone took 2,265. Dense updates at the front
saved no calls and added work. These counts establish no wall-clock gain.

## Competing methods and contract

A fixed tuple of immutable slots is the initial state. Each version is a tuple
of stages. Each stage is an ordered tuple of assignments
`(destination, source_indices, callback)`. All indices are valid. Callbacks
are pure, total functions of the current stage index, immutable constants and
the ordered tuple of pre-stage source values. Sources may repeat. Writes
commit in order, so only the last write to a slot in a stage survives. The
complete final tuple is observable by value. No intermediate effects, mutable
aliases, changing closures or exception behavior are supported.

- **Direct** executes every assignment. **Undo** retains the latest state and
  a log of pre-stage values for just the written slots. It finds the longest
  prefix of identical stage objects at the same indices, undoes the old
  suffix in reverse stage order and replays the new suffix. Each duplicate
  destination logs the same pre-stage value. Undo needs no full snapshots.
- **Slice** demands every final slot and walks stages backwards. Within a
  stage it takes the last writer of each required slot, then adds all its
  sources to the unresolved slots for the preceding stage. It replays only
  those assignments at their original positions. **Guard** is the previous
  version with direct prefix fallback after eight unchanged demand masks
  with every assignment retained.
- **Memo** combines a full reverse slice with per-stage dictionaries of
  previously computed winning values. It drops the entire changed suffix's
  dictionaries. In the unchanged prefix a hit supplies a constant assignment
  and stops the dependency walk for that value. A miss follows the sources
  normally. Results computed on misses fill gaps, keeping other entries in
  surviving rows. No value from a shifted stage is trusted.

This works because identical initial values and an identical prefix at the
same positions determine every winning value in that prefix. A stored value
was computed from a correct snapshot on all its declared inputs. A later edit
can expose an earlier dead value, so absence from the dictionary must trigger
discovery. An entire old partial state would be unsafe. Rebuilding equal
stages as fresh tuples loses identity hits safely.

## New application and accounting

Run `python3 -B independent.py`. Seeds 41 and 73 each start with 72 stages
in a two-dimensional assembly layout. A moving carrier and eight attachments
use integer quarter-turns and translations. Each stage advances the carrier
and places three attachments using prior frames or absolute coordinates.
Station number affects translation. Twelve edits mix inserts of identical
stages, swaps, deletions and replacements near both ends and in the middle.
Every relative placement performs one rigid transform composition.

Building inputs is common to all methods. The two traces create 150 stage
objects with 600 assignment descriptors and supply 1,884 stage references
over 26 full versions. All methods start cold per trace. No edit index is
supplied. Totals include the first evaluation and every later version.

| Method | Calls, seed 41 | Calls, seed 73 | Calls total | Compositions | Forward commits | Forward value stores |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 3,768 | 3,768 | 7,536 | 6,382 | 1,884 | 7,536 |
| Undo | 1,696 | 2,248 | 3,944 | 3,330 | 986 | 3,944 |
| Guard or slice | 1,158 | 1,107 | 2,265 | 2,226 | 1,884 | 2,265 |
| Memo | 570 | 704 | 1,274 | 1,239 | 1,040 | 1,340 |

All return 234 slot references. Undo initializes 18 state slots, the others
234. Undo and memo each do 922 prefix comparisons, allocate 986 persistent
rows and discard 842. Undo adds 3,944 log values, each requiring another
state read, and restores 3,368 on rollback. Memo probes 73 entries, hits 66,
adds 1,274 and drops 1,101. Peak logical entries are 292 for undo and 91
for memo. This excludes the retained program, row containers, dictionary
overhead and the live state. Up to one program is retained between calls.
Final disposal releases the remaining entries, outside the eviction counts.

The original methods inspect 1,884 stages, 7,536 destinations and 2,226
sources. Memo inspects 1,081, 4,299 and 1,239 respectively. Its temporary
plans hold 1,340 assignment references across 1,040 groups cumulatively.
A cached value can cut a long chain, explaining how 66 hits avoid 991 calls
relative to slice. Mask work scales with the number of integer digits needed
to represent the slots. Cache space is linear in current stages and stored
assignments. Memo only pays off if avoided evaluation and rollback work
outweigh planning, allocation, probes and replay. A caller with cheap dense
updates can use direct evaluation or undo without building a plan.

## Attempts to break it

Each family has 64 two-slot stages and one changing stage over 12 versions.
Counts are calls. Every output was checked against a separate interpreter.

| Changing stage | Direct | Undo | Guard | Slice | Memo |
|---|---:|---:|---:|---:|---:|
| Last, alternating which chain becomes visible | 1,560 | 152 | 792 | 792 | 152 |
| Last, both chains live | 1,560 | 152 | 1,560 | 1,560 | 152 |
| First, both chains live | 1,560 | 1,560 | 1,560 | 1,560 | 1,560 |

Late edits falsify any broad advantage over prefix reuse. With both chains
live, memo matches undo's calls but adds 174 destination tests and 22 probes.
Both do 715 prefix comparisons. Front edits defeat both caches. Memo adds
1,560 destination tests, 1,560 source visits, 1,560 stored values and 1,430
evictions. Direct needs none of them. The eight-stage guard reduces scanning
to 192 destination tests there but still skips no calls.

The checker also revisits A after B for all 961 ordered pairs of programs
of length zero to two from five possible stages. Explicit cases cover empty
inputs, repeated arguments, overwritten outputs and noncommuting operations.
A dead insertion shifts a surviving assignment and changes 7 to 9. Replies
are checked after subsequent edits and evaluator destruction.
