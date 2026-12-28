# Replaying a floor hockey penalty clock

A venue restores one side of its scoreboard from the period log. Its
display has one running two-minute penalty and room for one more waiting
penalty. These are local display rules. The result is the total seconds
left on that display at the end of each log, in input order.

There are 241 states. Zero means empty. A value from 1 to 120 is the
running balance. A higher value includes 120 seconds waiting behind it.
The waiting penalty starts immediately when the running one ends.

| Event byte | Meaning | Display action |
|---|---|---|
| 0 | One second of play | Count down by one, stopping at zero |
| 1 | Minor penalty entry | Add 120 seconds if a slot is free, otherwise leave the display alone |
| 2 | Opposing goal | End the running penalty and promote any waiting penalty |

No single event clears every starting state. For example, with 10
seconds left, the events `1, 0, 2, 0, 0` give balances of 130, 129,
120, 119 and 118. The goal starts the waiting penalty.

## Inputs

`cases(seed)` generates 32 independent twenty-minute periods. The clock
starts empty with probability 70 percent, with one penalty 25 percent
and with both slots occupied 5 percent. The running balance is uniform
from 1 through 120 when occupied. Each log contains 1,200 play seconds
and zero to five penalty entries and zero to three opposing goals.
The two counts are sums of independent uniform draws. Actions are
placed uniformly at elapsed seconds 0 through 1,200. A penalty entry
precedes a goal at the same time.

The synthetic logs omit stoppages, other scoreboard fields and any
penalty management beyond the two display slots. A saved starting
balance accounts for play before the recording.

## Manual replay

A tick or a goal always reduces a positive balance by at least one.
Thus 240 consecutive actions without a penalty entry guarantee zero.
`special` searches backward for the last penalty in a window of 240
bytes. If found, it continues immediately before that penalty. If the
window has none, replay can start with zero just after the window.
Reaching the beginning without finding such a window requires the
original balance.

Forward replay merges the positions of penalty entries and goals,
subtracts intervening tick counts with a floor at zero and uses the
supplied table for each action. The searches take linear worst-case
work with constant extra space per log. Dense actions can require many
searches. The shortcut is specific to these clock rules and final
balances.

Run `python3 -B check.py` to compare chronological table replay, a
separate two-slot model and the manual implementation. Checks include
empty logs, every single transition, full slots and boundary lengths.
