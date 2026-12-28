# Carton station display history

A packaging line dashboard reopens a station log. It shows the current
machine mode and the mode visible in the latest camera frame marked for
review. A new mark replaces the old one. Clearing the review leaves the
current mode alone. The display keeps only one pending frame.

| Event | Effect |
|---|---|
| 0 through 4 | Report waiting, positioning, folding, sealing or discharge, respectively |
| 5 | Mark a frame in the current mode |
| 6 | Clear the pending frame |

The state is the live mode plus five times a review code. Code zero means
no pending frame. Codes 1 through 5 represent marked modes 0 through 4.
This gives 30 states and seven event maps. Every report preserves the
review code. Both review actions preserve the live mode. No single event
resets the entire display.

For example, state 12 means folding with a positioning frame pending.
Events 3, 5, 4, 1 report sealing, mark that frame, discharge and position
the next carton. The final state is 21, with live mode 1 and review code 4.

## Inputs and implementation

Each seed produces 48 independent log excerpts with 1,024 to 2,303 mode
reports each. The initial mode varies, and a review is initially pending
with probability 1/8. After discharge the station waits with probability
1/4 and otherwise positions the next carton immediately. After each report
a frame is marked with probability 1/900. If no mark occurs and a review
is pending, it clears with probability 1/120. These probabilities describe
synthetic traffic only.

The specialist searches the raw bytes for the last mark and checks for
a subsequent clear. In the absence of a mark it checks the entire log for
a clear. A surviving mark takes its mode from the last report before it.
The live mode comes from the last report anywhere in the log. Missing
reports use the initial mode. With neither review action, the initial
review code survives.

This shortcut uses the fixed event meanings and works for any ordering,
including consecutive review actions. It needs the complete history and
only recovers the final display. Searches can scan the entire input and
use constant working space per history. A list holds one result per
history until the final tuple is built. A different event table would
require checking the rules again.

Run `python3 -B check.py` to compare with chronological table iteration
and an independent display model on both seeds and every event sequence
of length zero through three from every initial state.
