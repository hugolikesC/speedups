# Restore a customer service chat desk

After a reconnect, a support console rebuilds each desk's indicators from a
saved snapshot and the events since that snapshot. A desk has three chat
slots and a switch that pauses new assignments. Ongoing conversations can
finish during a pause. Only the final indicators are needed.

The state is the sum of the weights of the lit indicators. Each event reports
the new value of one indicator. All other indicators retain their values.

| Indicator | Weight | Set event | Clear event |
|---|---:|---:|---:|
| First slot occupied | 1 | 0 | 1 |
| Second slot occupied | 2 | 2 | 3 |
| Third slot occupied | 4 | 4 | 5 |
| Intake paused | 8 | 6 | 7 |

For example, start with the first slot occupied (state 1). Event 2 fills
the second slot, event 6 pauses intake and event 1 frees the first slot.
The final state is 10. Event 0 fills the first slot. No event resets the desk.

## Generated histories

Each batch mixes 32 recent snapshots with 0–8 events, 32 shift logs with
80–240 events and 32 longer archives with 1,600–3,400 events. The starting
snapshot is ready and empty with probability 70%, paused and empty with
probability 15%, and ready with one or more busy slots otherwise.

New assignments take the first available slot. Any active conversation can
finish next. Intake occasionally pauses and resumes after some or all active
chats finish, or immediately. The transition table also accepts repeated
reports and any event order because the reports describe observed state.

## Manual implementation

For fewer than 32 events, the specialist replays the supplied table directly.
For longer histories, it finds the last set event for each indicator and
checks whether any clear follows. If there was no set, it searches the whole
history for a clear. If neither event occurred, the initial value survives.
The selected updates can run in any order because they change disjoint bits.

The length cutoff is a heuristic. Each long history needs eight byte
searches. Rare or absent events can require full scans. Worst-case work is
linear in the total number of events plus the number of histories. Searches
use constant scratch space. The answer list and final tuple each hold one
entry per history. The method depends on fixed independent indicators.
It cannot handle conditional assignments or recover intermediate states.

Run `python3 -B check.py` with Python 3.10 or later from this directory.
The checks compare full ordered answers with chronological replay and cover
empty inputs, all single transitions, repeated events, cutoff boundaries,
a maximum-length history and retained results.
