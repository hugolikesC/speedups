# Endurance karting scoreboard

After a scoreboard reconnects, its lap display resumes from a checkpoint
and replays the scoring log for each kart. The output is the final value
of the two rightmost decimal digits for every kart in input order. Higher
digits and race standings are outside this display module.

A state from 0 to 99 represents the digits 00 through 99. Event 0 credits
one lap. Event 1 deducts one lap for a penalty or a duplicate crossing.
A credit at 99 displays 00 and a deduction at 00 displays 99. Starting at
99, two credits, a deduction and another credit leave the display at 01.

Each event permutes all 100 states. Applying the same events to two
different starting values preserves their difference modulo 100. No
suffix can erase the initial distinction, even when both displays wrap.

## Synthetic inputs

Each seed supplies four races of twenty karts each. A race has a nominal
volume of 650 to 850 updates after the checkpoint. Each kart has up to
140 fewer updates to model variation in pace and downtime. Its starting
digits are uniform, and each update independently has probability 0.004
of being a deduction. These are synthetic assumptions.

## Specialist and checks

For this fixed table, a history of length n containing d deductions
changes the display by n − 2d modulo 100. The specialist counts the
deduction byte with a built-in scan. It uses constant working space per
history beyond the answers and linear work in the number of histories
plus their total length. Saturation, resets or a requirement to show
intermediate displays would invalidate this shortcut.

Run `python3 -B check.py` with CPython 3.10 or later. The check compares
ordered results with chronological table replay for seeds 1 and 2, all
event sequences through length five from each starting state, an empty
batch and repeated wraps. It also rechecks previously saved answers.
