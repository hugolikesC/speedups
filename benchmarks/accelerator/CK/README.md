# Rehearsal time to reschedule

A theatre compares proposed rehearsals across a week. For each proposal
the board reports how many quarter-hour blocks must move elsewhere.
A rehearsal can use one space. A preview never reserves that space.
Distinct calls for the same rehearsal type and duration still occupy
separate positions on the board.

## Rooms and calls

Each day from `mon` to `sun` has a closing time and three spaces named
`stage`, `studio` and `meeting`. Times are minutes from midnight, and
durations are minutes. The 91 fields follow these rules.

* A room with status 0 is unavailable. Its other settings have no effect.
* Status 1 makes the room available from its release time until the day's
  normal close. A draft booking can change the handover and reset fields
  without changing this window.
* Status 2 replaces normal close with the contracted handover time minus
  the reset allowance for the next booking. An end before release gives
  zero time.

For example, `mon_close` is the ordinary Monday closing time. The stage
fields are `mon_stage_status`, `mon_stage_release`, `mon_stage_handover`
and `mon_stage_reset`. Each time or allowance ranges from 0 to 1,440.

| Type | Preferred space and setup | Alternate and setup |
| --- | --- | --- |
| 0 Technical cues | Stage, 30 minutes | None |
| 1 Blocking | Stage, 10 minutes | Studio, 20 minutes |
| 2 Script reading | Studio, 5 minutes | Meeting room, 10 minutes |

Item `36*d + 12*t + q - 1` encodes weekday d from 0 to 6 starting on
Monday, type t and length q from 1 to 12 quarter-hours. After setup, the
preferred room is enough if it fits the entire request. Otherwise the
calculation reads the alternate when available and uses the better
window. The score counts missing minutes. The second stage rounds up to
whole blocks.

For example, a 90-minute blocking call fits in a 120-minute stage window.
Confirming a hire can shrink the window to 60 minutes. After setup the
stage offers 50 minutes. A 105-minute studio window offers 85. The new
score is five missing minutes and the board shows one block to move.

## Traffic

The ordinary week starts with 20 proposed calls. Each day's review drafts
and confirms a hire, adjusts its handover, changes another room's status
and revises the call list. The touring schedule instead compares 32
options with different calls. Each new option replaces four to seven
days of room conditions together. Both apply all changes before previewing
the current list.

## Specialist and transfer

The specialist builds the three room windows once per affected day,
including all days at startup. It stores edits to inactive fields because
a later status change can activate them. Computing both eligible windows
up front is safe here. When the first fits, the better window also fits.

Let A be the usable minutes in the better room after setup, clipped at
zero. The missing block count is exactly `max(0, q - floor(A / 15))`.
Thus a single number, the complete blocks available capped at 12,
determines all twelve answers for a day and type. The specialist creates
the thirteen possible answer sequences locally. It replaces a sequence
only when this number changes. The 252 possible request codes fit in
a byte. Byte translation expands the current sequences in request order,
preserving duplicates. An identical list and unchanged sequences allow
the previous immutable reply to be reused.

A general runtime could share a calculation across requests that differ
only in duration and propagate changes only when the resulting block
count changes. It must still refresh the active dependencies when a
condition changes. The block count alone would be insufficient if callers
also needed the exact missing minutes or the identity of the room.

On the two checked ordinary weeks, direct evaluation examined 6,437 and
6,626 room windows respectively. Rebuilding affected days required 105
room evaluations in each week. The touring cases allowed no complete
reply reuse. These counts exclude table setup, list comparisons and
output copying. Short lists may not justify preparing every room.

Run `python3 -B check.py` for direct replay and an independent check
that fits one block at a time. Tests cover the two generated weeks and
touring schedules, every item code, changed read dependencies, exact
types, repeated calls and retained replies.
