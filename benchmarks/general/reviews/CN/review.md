# Ordered replay on revised temperature logs

**Verdict — a useful niche optimization.** Dynamic input checks transfer
well to independent channels. The three-token index can miss nearly all
reusable work in an ordinary low-variation log. I found no incorrect reply.
The counts below include cold starts and do not establish a time saving.

## Independent application and control

Each temperature command selects a room. Heating turns on below 18, turns
off above 22 and retains its previous state between those thresholds. Each
answer includes the room, latch and whether it changed. All latches are
returned at the end. Each row uses eight distinct inputs and one fixed step
and schema. All methods see the same versions in the same order.

The review assumes a fixed deterministic step on bounded integer slots,
immutable emissions observed by value, and all mutable reads and writes
through the port. Hidden state or externally visible intermediate writes
would invalidate replay.

The independent **Ends** baseline saves the preceding version in chunks of
up to 32 with whole-state checkpoints. It reuses an exact prefix when the
initial state agrees, matches nonoverlapping chunks backwards from the
end, executes the gap and checks for full state convergence at successive
suffix checkpoints. From convergence onward identical remaining commands
force identical outputs and state. Ends drops versions exceeding 32 retained
chunks and runs inputs over 1,024 commands directly. All tested versions fit.

## Actual step calls

| Revisions | Direct | Ends | Target | Neighbor | Screened |
|---|---:|---:|---:|---:|---:|
| Rooms | 6,144 | 5,920 | 992 | 992 | 992 |
| Shift | 6,148 | 5,924 | 996 | 996 | 996 |
| Daily | 6,144 | 992 | 5,952 | 992 | 992 |
| Alternate | 6,144 | 5,920 | 3,136 | 5,920 | 3,136 |
| Drift | 6,144 | 5,952 | 5,056 | 5,952 | 5,952 |
| Latches | 6,144 | 6,144 | 6,144 | 6,144 | 6,144 |

**Rooms** edits the last sample of the first of 16 room logs. Its latch
continues to differ while the other 15 rooms run independently. The target
skips 5,152 steps. Ends cannot validate the suffix. **Shift** also inserts
or deletes one neutral sample at that boundary.

**Daily** contains 32 days of 24 hourly samples in one room. Most readings
are 20, with morning and afternoon excursions whose hours vary. The first
day's correction stops affecting state at the afternoon reset. The first
version has 24 different 32-command spans but only five distinct triples.
The target replaces 53 of 58 stored records over the run and reuses six
blocks. Ends reuses the equivalent of 161. The target's exact comparison
prevents false hits, but the index loses the right candidates.

## General change and failure modes

The target selects one record per triple of first, middle and last tokens.
**Neighbor** retains records in previous execution order. Predict the next
record after an exact match, advancing one on a miss. At each candidate
start prefer that record if its triple matches, otherwise use the last
record for the triple. Verify the full span, execute any intervening gap,
check all read-before-write values, restore every final write and append
the ordered emissions. Prediction only selects a candidate. A first
differing read is impossible. Either the guard checked its entry value or
an identical earlier write determined it. Two banks of 32 records cap
live records at 64, with at most 32 input and write pairs per record.

**Alternate** switches between two histories for the other 15 rooms. The
target remembers older spans while Neighbor forgets them. **Screened**
chooses Neighbor only if the first input has at least four sampled blocks
and at most half as many distinct triples as blocks, otherwise it keeps the
target. It samples up to 32 aligned blocks. This adds 24 triple constructions
and set insertion attempts here, before the ordinary cold fill. The threshold
is heuristic. **Drift** starts with a repetitive single-room history then
switches to alternating histories.
The screen picks Neighbor and pays for 896 more callbacks than the target.

**Latches** flips every starting latch and uses only neutral readings. No
step is saved. The target still performs 252 index lookups, 1,664 traced
accesses and 28 failed state checks.

## Work beyond the calls

Each method initializes and freezes the state and assembles and freezes
one reply per command. Each executed step reads a slot and may write one.
On Rooms the target makes 400 writes versus 2,444 direct. It also builds
409 triples, performs 385 index lookups and 175 span tests, slices 5,600
candidate and 992 new token positions, tracks 1,392 accesses, checks 210
slots, restores 210 and stores 92 pairs across 31 records. Ends copies
2,960 checkpoint slots. Each recorded span buffers its replies separately.

On Daily, Neighbor spends 195 prediction checks and seven index lookups,
tests 6,048 token positions in slices, traces 1,069 accesses, checks and
restores 161 slots each and rebuilds 192 index entries. Ends needs 5,600
candidate positions, 14 state checks, seven restored slots and 31 snapshot
slots. Both slice 992 new positions. Ends is attractive here. Skipped step
work must cover all discovery, buffering and maintenance, which cheap
thermostat steps may fail to do.

## Reproduction

Run `python3 -B independent.py` for the independent methods. Pass the
reviewed directory containing `experiment.py` as the sole argument to add
the target and screened comparisons. The script checks every ordered reply
and final state against direct execution, counts real callback entries and
rechecks saved values after engine deletion. It also tests 81 four-command
cores in 324 runs with shifted starts, aliases, conditional reads, overwrites,
tails and empty inputs.

Printed token counts are slice lengths and upper bounds for equality
comparisons. A target store includes table membership and assignment.
`indexed` counts target assignments, Neighbor bank appends with index
updates or Ends retained chunk references. `replaced` and `evicted`
describe the target's persistent table. The other methods retire their
previous bank on each call. The cold diversity audit is a separate test
diagnostic. Only the screened method uses and pays for a survey.
