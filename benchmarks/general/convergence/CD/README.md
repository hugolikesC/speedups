# Basketball drill possession clock

A gym scoreboard needs the final display for each independent excerpt of a
practice session. The drill allows 12 seconds for a fresh possession and
6 seconds for a second chance. A controller sends a pulse every tenth of a
second, even during a stoppage. The display includes both the time left and
whether the countdown is running.

## States and events

State 0 means expired. States 1 through 120 hold that many tenths on the
display. States 121 through 240 count down with 120 subtracted from the
state to get the remaining tenths.

| Code | Event | Effect |
|---|---|---|
| 0 | Pulse | Subtract one tenth while running. The last tenth expires the clock. |
| 1 | Play | Start a held clock. |
| 2 | Hold | Freeze a running clock. |
| 3 | Fresh possession | Set 120 tenths on hold. |
| 4 | Second chance | Set 60 tenths on hold. |
| 5 | Add | Add one tenth on hold, up to 120. |
| 6 | Subtract | Remove one tenth on hold, down to expiry. |

An inapplicable command leaves the display unchanged. Only a fresh possession
or second chance can restart an expired display, and play must then begin.

For example, start in state 180. A second chance followed by play and 12
pulses leaves 48 tenths running. Hold, subtract once, resume and wait five
pulses. The final state is 162, meaning 42 tenths running.

## Input and replay

Each seed produces 24 excerpts of 2,300 to 3,900 messages. Excerpts can
begin in any state and end partway through a possession. Runs of pulses
alternate with short operator sequences. Occasional whistles interrupt play
and allow corrections while the clock is held.

The manual implementation searches each raw history backwards for the last
possession setting. Its successor is independent of prior state. After it,
expiry persists because neither setting occurs again. The implementation
replays the remaining commands through the supplied table except for the
final run of pulses, which it applies by subtraction with saturation at zero.

The searches and suffix copies occur on every call. Work is linear in the
number of histories and event bytes. Temporary byte storage is bounded by
the longest history. A stream with few settings and frequent controls can
require nearly full replay. The shortcuts depend on this clock's encoding
and rules. They do not apply to arbitrary transition tables or to requests
for intermediate displays.

Run `python3 -B check.py` with Python 3.10 or later to compare the manual
implementation with chronological table replay, including every single
transition, empty inputs and saved replies.
