# Restoring a support desk after reconnecting

Each history is the action log of one support console. Replaying it restores the selected queue, whether automatic assignment is paused, and the phase of the foreground case. The result is one integer per history in input order. The log contains no message text or case identifiers.

## State and actions

The state is `10 * queue + 5 * paused + phase`. Queue numbers 0, 1 and 2 mean general, delivery and returns. A pause flag of 1 blocks automatic assignment. Manual actions remain available. Phases 0 through 4 are idle, reading, drafting, on hold and wrapping up.

| Code | Action | Effect |
| --- | --- | --- |
| 0 | Open a case | Enter reading from any phase |
| 1 | Draft | Reading becomes drafting |
| 2 | Cancel draft | Drafting becomes reading |
| 3 | Hold | Reading or drafting becomes on hold |
| 4 | Recall | On hold becomes reading |
| 5 | Send | Drafting becomes wrapping up |
| 6 | File | Wrapping up becomes idle |
| 7 | Transfer | Reading, drafting or on hold becomes idle |
| 8, 9 | Pause, accept | Set the pause flag to 1 or 0 |
| 10, 11, 12 | Select queue | Set the queue to general, delivery or returns |

An inapplicable action leaves the state unchanged. Queue and routing changes leave the foreground phase alone. Opening a case replaces the foreground view and preserves both settings. No event resets the entire console.

For example, starting at 0, the actions `12, 8, 0, 1, 5` select returns, pause automatic assignment, open a case, draft a reply and send it. The resulting state is 29.

## Traffic and implementation

The generator makes 72 independent histories of 640 to 1,279 actions. Runs of 8 to 24 routine replies or triage transfers alternate with short exceptions involving edits, holds, handoffs and occasional setting changes. A recording can stop in the middle of a case.

The specialist searches backwards for the last open action. In the preceding prefix, only the last assignment to each setting matters. The two assignments commute, and any absent setting retains its initial value. The specialist applies those assignments through the supplied table and replays from the open action onward. With no open action it replays the entire history.

This relies on the exact workflow rules. It would need revision if opening a case depended on availability or if the caller needed earlier case outcomes. Up to six byte searches can scan long stretches. Work is linear in total actions plus history count, with a temporary slice of at most one history and an ordered result buffer. No state carries across calls.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
