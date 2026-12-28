# Parcel tracking across sorter transfers

A warehouse dashboard reconstructs the position and destination lane of
each parcel from a separate log. Position is the belt encoder phase within
one carrier pitch, measured in 32 ticks. The destination is one of eight
lanes in the current bank. The dashboard needs the final pair for each
parcel in input order. It encodes the pair as eight times the phase plus
the lane, using states 0 through 255.

## Event rules

Each message affects at most one coordinate. A lane number is local to the
current bank. Transfer messages translate that number into the next
bank's numbering convention.

| Code | Effect |
| --- | --- |
| 0, 1, 2 | Move by one tick, four ticks or one tick backward, wrapping modulo 32 |
| 3 | A reference sensor aligns the phase to zero and preserves the lane |
| 4 | Mirror the lane order at a transfer |
| 5 | Interleave two banks of four, mapping lanes 0 through 7 to 0, 2, 4, 6, 1, 3, 5, 7 |
| 6 through 13 | For code c, only parcels assigned to lane c − 6 switch to its paired neighbour. The pairs are 0 and 1, 2 and 3, 4 and 5, 6 and 7 |
| 14 through 21 | Code c assigns lane c − 14 and preserves the phase |

For example, state 242 means phase 30 and lane 2. Events
`1, 4, 3, 2, 11, 0, 0` advance four ticks, mirror the lane to 5, align
the phase, jog back, divert from lane 5 to 4 and advance twice. The final
phase is 1, so the returned state is 12.

## Workload and specialist

The generator makes 80 to 87 synthetic parcel histories. Each covers six
to eleven conveyor legs with 72 to 119 motion packets per leg. Transfers
use either lane map. Alignment, lane diversion and reassignment reports
occur occasionally at the start of a leg. No event resets both coordinates.

The specialist finds the last phase alignment in the raw log. After that
point the three motion types add fixed increments, so their counts suffice.
Without an alignment it includes the initial phase. It removes motion and
alignment codes from the entire log and applies the remaining table rows
in order to the lane. A lane operation preserves phase, so indexing with
a phase of zero gives the updated lane directly. A reassignment can occur
on either side of an alignment.

This decomposition requires independent coordinates and additive motion.
It cannot handle a diversion that depends on encoder phase. The scans take
linear work and filtering can require a temporary byte string as long as
one history. A log dominated by lane commands still requires replay of
those commands. Empty histories retain their initial states.

Run `python3 -B check.py` with Python 3.10 or later. The checks cover both
seeds, all single transitions, ordered pairs of events at boundary states,
long logs, empty inputs and retained results.
