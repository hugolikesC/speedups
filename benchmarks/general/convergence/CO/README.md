# Volleyball serving panel

A practice scoreboard records the winning side after each rally. On
reopening a session the operator needs the two rotation dials and the side
due to serve. Point totals are tracked separately. Each history is one
independent session, and the answer tuple gives the final panels in order.

Each dial counts from 0 through 5 in service order and wraps around. The
side bit is 0 for home and 1 for away. A panel is the integer
`12 * home + 2 * away + side`, giving 72 possible states.

| Code | Event | Effect |
| --- | --- | --- |
| 0 or 1 | Home or away wins the rally | The winner serves next. Advance its dial once if it was receiving. |
| 2 or 3 | Coach selects home or away to serve | Change only the serving side. |
| 4 or 5 | Correct the home lineup | Advance or reverse its dial by one. |
| 6 or 7 | Correct the away lineup | Advance or reverse its dial by one. |

For example, start at panel 0 and apply `1, 1, 2, 1, 4`. Away wins
twice, advancing once. The coach assigns home to serve. Away wins again
and advances a second time. After the home correction the dials are 1
and 2 with away serving, giving panel 17.

## Inputs and specialist

Each seed generates 96 sessions of eight drills with 45–60 rallies per
drill. The initial panel supplies the opening server. A coach selects
the server for each later drill. A drill has an eight percent chance of
one dial correction at the start. The home win probability varies by
session, with a small advantage for the receiving side. These are
synthetic practice assumptions. No event resets the entire panel.

The specialist removes dial corrections and adds their signed totals
separately. This works because a correction never affects who serves,
and additions commute modulo six. Prepending the initial side supplies
the predecessor of the first rally. Home advances on adjacent pairs
`1,0` and `3,0`. Away advances on `0,1` and `2,1`. Each pair consists
of different bytes, so occurrences of the same pair cannot overlap.
The last remaining byte gives the serving side in its low bit.

The method uses built-in byte scans and temporary copies linear in the
length of one session. It requires the specified event meanings. An
absolute dial replacement or a change in the rotation rules would
require a different calculation.

Run `python3 -B check.py` here with Python 3.10 or later. It compares
against chronological table replay for both seeds, every history of
up to three events from every state, and longer edge cases.
