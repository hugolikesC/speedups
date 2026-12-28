# Restoring a service desk rotation

A dispatch panel routes work around six desks. It shows which desk is next and marks a callback as due after three live enquiries since the last callback. The reminder is advisory because there may be no callback waiting. Restoring a panel from a snapshot and its event log requires only the final state.

## Rules

Desks are numbered 0 through 5. Cap the live enquiry count at three. Encode the state as four times the next desk number plus this count, giving 24 possible states.

| Event code | Meaning | Effect |
|---|---|---|
| 0 | Assign a live enquiry | Advance one desk and increase the count up to three |
| 1 | Assign a callback | Advance one desk and clear the count |
| 2 | Skip an unavailable desk | Advance one desk and preserve the count |
| 3 | Hand over to a new shift | Return to desk zero and clear the count |

Desk five wraps to desk zero. For example, state 22 means desk five with two live assignments recorded. A live assignment, a skip and a callback leave desk two next with a clear count, giving state 8. If a handover follows the first assignment, then a live assignment, a skip and another live assignment give state 14.

## Workload and specialist

`cases(seed)` creates 120 independent synthetic logs of 280 to 400 events. Each starts from a uniformly drawn snapshot. At each step a handover has probability 0.5 percent and a skip has probability 7.5 percent. The callback probability rises from 12 to 60 percent when the reminder is on. The remaining events are live assignments. These are simulation choices.

`special(label, table, histories)` searches backwards for the last handover. If present, its transition supplies the new starting state. Otherwise the initial snapshot and the entire log apply. Each event in the remaining suffix advances the desk once, so its length determines the rotation. Only live assignments after the most recent callback in that suffix contribute to the count. Without such a callback, the starting count carries forward.

The method returns one integer per log in input order. Empty logs retain their initial state. The byte searches and count use indices into the original log, with no cached positions or copied suffixes. They may scan the entire log several times. The rule requires this event table. A desk that stays in place after a callback or a skip that clears the count would require different logic.

Run `python3 -B check.py` on Python 3.10 or later. The checks compare full results against chronological table lookup, including every starting state and event combination through length five.
