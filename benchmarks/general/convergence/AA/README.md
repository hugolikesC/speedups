# Basketball shooting streaks on a season scoreboard

A scoreboard shows each team's current streak of makes or misses separately
for two-point and three-point field goals. Each indicator has seven bars
and shows the direction of the streak. Seven lit bars mean seven or more.
An attempt of the other kind leaves the indicator unchanged. Streaks carry
across games. Free throws are outside this feed.

## Encoding and example

Events 0 and 1 are a missed and a made two-pointer. Events 2 and 3 are a
missed and a made three-pointer. Each indicator uses a digit from 0 to 14.
The neutral digit is 7. Subtract the length of a miss streak from 7 or add
the length of a make streak to 7, capping either length at seven. The state
is the two-point digit plus 15 times the three-point digit. A fresh season
starts at 112.

From neutral, events 1, 2, 1, 3 leave two made two-pointers in succession
and one made three-pointer after a miss. The resulting digits are 9 and 8,
so the answer is 129. No single event erases the whole state. An arbitrarily
long run of two-point shots preserves the initial three-point digit.

## Data and specialist

Each seed generates 24 synthetic team histories. Each team plays 36 to 42
games with 62 to 87 attempts per game. Its three-point attempt share and
two make probabilities are drawn once per team. Attempts are independent
given those parameters. This models a season feed without game boundaries,
score corrections or individual player records.

The specialist uses the fixed scoring rules for all 225 starting states.
For each shot type, two reverse byte searches identify the last make and
miss. If a make came last, count makes after the last miss. If a miss came
last, count misses after the last make. If the opposite never occurred,
extend a matching initial streak. If neither occurred, retain the initial
digit. An empty history preserves both digits.

The searches and counts use the original bytes without copying a suffix.
A rare or missing outcome can force a scan of the entire history. Work is
linear in history length in the worst case, with constant temporary storage
per history beyond the output. A different transition table would require
a new specialist.

Run `python3 -B check.py` here to compare with chronological replay,
including every single transition, empty inputs, interleaved shots,
saturation and a long gap between two attempts of the same kind.
