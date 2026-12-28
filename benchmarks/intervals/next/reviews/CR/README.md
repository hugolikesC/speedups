# Auditing ordered interval results with a print strip

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
trusted source files and assertions enabled. The audit compares both
implementations with independently calculated answers. An unexpected
value, type or opaque operation raises an exception.

## Editing a preview

Every command prints a mark at the current roller phase and advances by
a specified amount. The expected preview records absolute position, ink,
phase and a Boolean flag for phase zero. It computes phases from total
displacement. The scan callback instead updates the phase after each mark.
Repeating one command keeps its original position. Concatenating previews
in the wrong order changes the result.

The same traces run with one and thirteen phases for each of two seeds.
They include overlapping intervals, a clipped last block, empty reads,
repeated writes to one position, and several batches before a full read.
Starting phases 0, 4, 8 and 12 can collide in the same four-way tile slot.
Both items and summaries are immutable objects that reject hashing,
comparison and truth testing.

## Reusing cycles after edits

The adverse roller has four startup phases, a five-phase cycle, a separate
three-phase cycle and a stationary phase. A short walk starts inside a
cycle before a longer walk reaches it from startup. Other requests enter
at different phases, switch cycles and return to earlier starts. A temporary
replacement locks the roller before a second edit restores cycling.

The answer includes mark count, ink mass and the sum of each mass times
its one-based position. Appending a strip shifts its moment by the preceding
length times its mass. The oracle sums the arithmetic progression of positions
for each phase, including counts up to 2⁶³−1. Repeating the same item at
131 offsets tests position dependence and crosses the walk cache reset
threshold.

## Scope

| Calls per implementation | Query | Repeat | Replace | Clear |
|---|---:|---:|---:|---:|
| Four preview traces | 408 | 148 | 80 | 8 |
| Cycle trace | 0 | 453 | 2 | 1 |
| Total | 408 | 601 | 82 | 9 |

All 1,100 calls per implementation passed. The audit also checked 2,018
saved replies after releasing the engines. The moment can distinguish many
ordering errors but different strips can share the same moment and mass.
Only the short previews check every mark. The checks cover valid sequential
calls and do not establish behavior for all transition graphs.
