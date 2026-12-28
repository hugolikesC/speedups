# A missed frame boundary and a costly way to notify two recipients

The integer tests agree on all three applications. The documented frame
interface requires positive durations and integer advances. If positive
durations include floating point values, one slot and two samples suffice
to produce an extra event and an incorrect final frame.

## A boundary crossed twice

The complete job is

```python
("frames", ((7, (0.6, 0.6)),), ((2, None), (1, None)))
```

At progress 2 and 3, frame 1 is visible. Between samples the clip returns
to frame 0 and advances to frame 1 again. Only the first sample changes
the displayed frame. Direct evaluation and an independent simulation
return `(((0, 7, 1),), ((7, 3, 1),))`. The deadline implementation returns
`(((0, 7, 1), (1, 7, 0)), ((7, 3, 0),))`.

At the first sample the computed phase is 0.8. The expression
`2 + 1.2 - 0.8` rounds to 2.4000000000000004. Adding the next hold gives
3.0000000000000004. The comparison at progress 3 now accepts a single
transition. The second crossing was due at that sample. Deleting a sample,
a hold or the slot, or decreasing either advance by one, removes this
discrepancy.

Both exact interpretations of the holds give the expected result. The
test checks exact fractions of the binary inputs and exact three-fifths.
For schedules specified in decimal units, use integral ticks or exact
rational durations from the start. To preserve the existing direct
function's floating point behavior over all inputs, evaluate floating
clips directly at each sample. Converting arbitrary floats to rationals
can change the direct function's own rounding. If only integer holds are
intended, specify and validate that restriction at the interface. No
integer failure was found.

## Two recipients can still require a full projection

A separate limit applies even with exact arithmetic. Give 192 slots
three rules. Two singleton groups change every row and 190 slots stay
quiet. There are 192 rows and no edits. The constructions are

* Two clips with two and three unit holds, plus a single-frame clip.
  Each sample advances one unit.
* Players with scales 1 and 2, plus a scale above the total points.
  Row j, counting from 1, awards 2j points. Total progress j(j + 1)
  reaches level j for scale 2. The previous level for scale 1 is below
  2j, so the award covers at least the next level.
* Parts with zero stock and usage equal to pack size, one unit for one
  bin and two for the other. The other bins have stock for all 192
  advances of one unit each.

The scan visits three tracks and two are due each time. The sparse test
would require twice the hit count times the bit length of three to be
less than three. It stays false. The heap's selective dispatch branch
therefore never runs. Both changed groups trigger a projection across
all owners. Frames also project a mask when a changed frame is zero,
on multiples of two or three, for 128 additional projections.

| Application | Derived projected entries | Events | Positions gathered by demonstration |
| --- | ---: | ---: | ---: |
| Frames | 61,440 | 384 | 384 |
| Levels | 36,864 | 384 | 384 |
| Parts | 36,864 | 384 | 384 |

The first column of counts follows from the submitted branch conditions.
It excludes subsequent filtering and setup. The demonstration counts
its own work, including 576 group visits per job. Both approaches must
initialize 192 slots, construct every event and return 192 final slots.
These counts describe different operations and imply no runtime ratio.

## Choose dispatch separately from scheduling

During a scan, record each changed group and add its member count to E.
Apply the same recipient threshold already used during queued wakes.
For small E, collect and sort the affected physical positions. Each
position has one owner. Sorting restores slot order even after swaps
and for duplicate IDs. Testing explicitly for a missing notice preserves
frame zero. For larger E, keep the linear pass over owners.

The demonstration uses compact member lists and an inverse offset per
slot. Removal fills the hole with the last member and updates its offset.
Edits take effect after dispatch. It scans all groups to isolate this
decision and can lose work when many independent deadlines are quiet.
On the constructed family the group count stays three. With N slots
and R rows, dispatch drops from N times R projected entries to sorting
two positions per row. Setup and finalization still take linear work
in N. The same issue occurs when two small notification topics update
together while most subscribers follow one idle topic.

## Reproduction

Run `audit.py` with the original trial file followed by the improved file.
The independent per-slot simulation consumes frame holds, spends points
one level at a time and debits inventory before buying packs. It checks
ordered events, final slots and exact nested types against direct
evaluation, the deadline implementation and the dispatch demonstration.

The 4,800 exhaustive jobs cover every assignment of two rules to four
slots and two rows drawn from ten advance and edit combinations, followed
by two observations. Thirty more jobs exercise empty inputs, large
integers, queue rebuilds, stale and duplicate deadlines, slot replacement,
track reuse, projection and the skewed workloads. Across 4,830 integer
jobs each method returned 45,457 events and 21,606 final entries.
Ninety saved answers were checked again. The fractional checks run last.
The supplied implementation exits the audit with a visible assertion
failure on the two-sample job above.
