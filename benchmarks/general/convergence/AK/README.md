# Restoring the boarding code on a loop bus ticket printer

A ticket printer on a two-way circular bus route prints the boarding stop
and direction on each transfer. To recover those fields for the next
ticket, replay the movement log since the last saved setting. Ticket sales
leave the setting unchanged and are outside this log.

The 24 stops are numbered clockwise from 0 through 23. Code `2s` means
stop s clockwise and `2s + 1` means the same stop counterclockwise.
Each history starts at its own saved code. The four commands are

| Byte | Effect |
|---|---|
| 0 | Advance one stop in the current direction. |
| 1 | Advance two stops, passing one on an express run. |
| 2 | Correct the display by moving one stop against the current direction. |
| 3 | Reverse direction at the current stop. |

For example, start at code 46, stop 23 clockwise. Commands 0, 1 and 2
move the display to stops 0, 2 and 1. Command 3 reverses direction and
command 0 then reaches stop 0 counterclockwise. The answer is 1.

## Histories and limits

Each seed supplies 48 independent logs. Each covers 9 through 12 shifts
of 80 through 120 movement commands each. At a shift change the direction
reverses with probability one third. A quarter of shifts are express in
expectation. Corrections have probability 1/128 per movement. On express
shifts a quarter of the other movements skip a stop in expectation.
These are synthetic operating assumptions.

All four commands permute the 48 states. Their composition is also a
permutation, so two different saved codes stay distinct under every common
history. The log contains no absolute stop assignments. Losing the starting
code cannot be repaired by replaying more of these commands.

## Manual solution

`special` splits at reversals. Within a leg each command contributes one
step by default. Each express command adds one more and each correction
subtracts two from that default. The sign alternates between legs,
starting with the saved direction. Empty legs preserve consecutive or
trailing reversals. The final stop wraps modulo 24.

This calculation depends on the specified circular route and event
meanings. It takes linear work in the number of histories and event bytes.
Splitting allocates temporary pieces proportional to the current log
length. Each call returns one final code per history in input order.

Run `python3 -B check.py` with Python 3.10 or later. Checks use chronological
table lookup for both seeds, every command sequence up to length four from
every starting code, empty inputs, long reversal runs and retained answers.
