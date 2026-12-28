# Ordered fold replay in production scheduling

**The result is a useful niche optimization.** Sharing across versions can pay
when many proposed edits leave a long common interior and states recur.
It can also do every transition in direct replay plus substantial indexing
work. The choice based on edit geometry cannot distinguish these outcomes.
I found no wrong answer in the tested cases. These are operation counts,
with no inference about elapsed time.

## New application and controls

A synthetic plan starts with a lane from 0 through 3 and a nonnegative
clock. A task adds its duration plus the lane number. A material release
sets the clock to the larger of its current value and the release time.
Each proposal requests the exact final lane and clock. A late start can
disappear after a wait, while the lane continues to matter.

The independent oracle splices immutable tuples at current coordinates
and folds from the seed at every request. Every implementation must return
the same ordered replies and final sequence. The tests retain previous
results for comparison after later runs. They include hidden changes,
length changes, duplicate reads, an empty version and a valid `None` reply.

The independent `window` baseline finds an untouched prefix and suffix in
one pass. Minimize the edit position and pre-edit distance from the cut's
right edge to the end over all nonempty edits. These minima protect the
same original occurrences by induction. Keep only the middle in a mutable
list, fold the prefix once, and replay the middle on each dirty read.
Memoize complete suffix results by incoming state. This needs the same
pure transition and immutable, behaviorally interchangeable equal states
as the reviewed fold. It needs no algebra or foreknowledge of answers.
It loses all sharing when edits reach both ends.

## Improvement under a fixed probe budget

`spaced` changes only the suffix checkpoints. For length L let m be the
maximum probe count on the geometric schedule 0, 1, 5, 21, 85, …
Use stride `ceil(L/m)` from offset zero. This can also be applied per
slice. The implementation tests it on one guaranteed unchanged suffix.

When two paths meet, they remain equal through this suffix. The first
earlier path through a checkpoint stores its final answer there. A path
that hit earlier already shares that answer. Consequently the delay from
first convergence to reuse or completion is at most `ceil(L/m) - 1`
transitions. This worst gap is optimal for a fixed placement of at most
m starts including zero. The m blocks must cover L transitions, so one
has at least `ceil(L/m)` steps. Converging just after that block starts
attains the bound. Early convergence can favor the geometric schedule.

## Attempts to break the result

Each row has 24 proposals alternating four lanes. The first four rows
replace the start before a common 341-event suffix. Starts either recur
or have distinct delays. The release at time 3,000 makes all delays on
each lane converge. The final row also changes the last task separately,
leaving a shared interior and producing 24 distinct replies.

| Family | Direct | Aligned | Coalesced | Window | Spaced |
|---|---:|---:|---:|---:|---:|
| Recurring starts | 8,208 | 8,208 | 1,388 | 1,388 | 1,388 |
| Release at event 86 | 8,208 | 8,208 | 8,208 | 8,208 | 4,148 |
| Release at event 1 | 8,208 | 8,208 | 1,408 | 8,208 | 2,768 |
| Distinct starts, no release | 8,208 | 8,208 | 8,208 | 8,208 | 8,208 |
| Both ends edited | 8,232 | 8,232 | 1,412 | 8,232 | 8,232 |

The selector picked coalescing in every row. At event 86 the geometric
schedule has just probed at offset 85 and never probes again. Spacing
checks at 138 and pays 80 probes and 58 stores versus 120 and 115.
With no release, coalescing adds 100 slice scans, 48 slot visits, 120
probes, 115 stores, 51 slice writes and 324 shifts while saving zero
calls. For both-end edits it saves 6,820 calls at a cost that includes
894 scans, 72 slot visits, 40 probes, 20 stores and 923 shifts.

To avoid relying on one selected offset, I moved the release through
**every position of a 96-event suffix**, with 16 distinct starts per
queue. Spacing used fewer calls in 74 queues, tied 11 and lost 11.
Both strategies permit five probes per complete suffix traversal.
The following totals use maximum peak entries across queues.

| Method | Calls | Extra setup | Scans | Slots | Probes | Stores | Peak | Writes | Shifts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct | 148,992 | 0 | 0 | 0 | 0 | 0 | 0 | 10,848 | 0 |
| Aligned | 148,992 | 0 | 0 | 0 | 0 | 0 | 0 | 170,688 | 0 |
| Coalesced | 120,636 | 0 | 6,528 | 3,072 | 7,356 | 5,968 | 75 | 3,360 | 14,592 |
| Window | 148,992 | 1,536 | 0 | 0 | 1,536 | 1,440 | 15 | 1,632 | 0 |
| Spaced | 104,832 | 2,016 | 0 | 0 | 6,240 | 5,000 | 75 | 1,632 | 0 |

Each method processes 1,536 edits and emits 1,536 replies plus 9,312
final items. Extra setup counts the window discovery pass and any
stride iterations. Coalescing includes its layout in scans, writes and
shifts, initializes one state per reply and updates one per slot visit.
Its layout can take quadratic work in the number of edits. Window
discovery is linear in the queue length. Edits still shift references
in the middle. For Q reads and at most m checkpoints, the spaced method
keeps at most Qm memo entries plus the mutable middle and outputs.
Selecting a plan separately costs one more pass over the records.
Aligned also makes 138,240 equality tests. Writes count list or slice
records. A memo store also uses one temporary path entry. Dictionary
counts assume ordinary hashing. A scan, a shifted reference and a
transition can have very different costs.

## Stronger application-specific alternative

For these endpoint replacements, `lane_plan` scans the fixed interior
once. With cumulative base duration B and task count k, a release at t
imposes a lower bound `t - B - k*lane` on the effective start. Keep the
maximum bound per lane, initially zero. At a read, clamp the proposed
start, add the final interior duration and process the last event.

Across the sweep this takes 9,120 interior visits, 380 bound updates,
1,536 endpoint edits, 1,536 formula evaluations and 1,536 last steps,
plus the same outputs. It keeps four bounds and no replay dictionary.
This is the stronger scheduling choice where that recurrence applies.
For opaque transitions, use sharing only when avoided transitions
justify the extra discovery, storage and lookup work.

## Replay

Run `python3 -B independent.py` for the standalone controls. To include
the reviewed implementations, pass the inspected `experiment.py` as the
sole argument. Python 3.10+ and the standard library suffice.
