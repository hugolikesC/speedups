# Reversible factory carrier indexing

A closed conveyor moves 24 numbered workpiece carriers past a transfer
gate. Given the starting carrier, drive mode and an ordered log of relative
commands, recover the carrier at the gate and the mode at the end of each
log. Histories are independent and the result tuple follows input order.

States 0 through 23 encode the carrier number in forward mode. Add 24 for
reverse mode. Event 0 advances one carrier in the current direction, with
wraparound. Event 1 reverses the drive without moving a carrier.

Starting at state 0, advancing then reversing gives state 25, carrier 1 in
reverse. Reversing then advancing gives state 47, carrier 23 in reverse.
The two logs have identical event counts.

## Generated histories

Each seed produces 32 logs of 1,400 to 2,600 events with independently
chosen initial states. A production run covers two to ten revolutions
in whole carrier steps, then the drive reverses. With probability four
fifths the line revisits one to five carriers and reverses again. Otherwise
the next run continues in the new direction. Recording stops at the
chosen event count, possibly during a revisit. These are synthetic traffic
assumptions. Every logged movement is assumed to complete.

## Specialist and limits

Split the log at reversals. Odd-numbered runs, counting from zero, travel
against the initial direction. Subtract twice their combined length from
the number of advances to get signed travel relative to that direction.
Apply the initial direction, reduce modulo 24 and toggle the mode for an
odd reversal count. Empty runs preserve the effect of consecutive reversals.

The specialist assumes this encoding and these two operations. Splitting
scans the input and can copy a linear number of bytes. Run boundaries also
require temporary storage proportional to the number of reversals. Rapid
direction changes create many short runs.

An advance permutes carriers within each mode. Reversal exchanges the
modes and is its own inverse. Every sequence therefore permutes all 48
states. No suffix can erase a distinction between two starting states.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
chronological table lookup with the specialist on seeds 1 and 2 and every
event string through length seven from every starting state.
