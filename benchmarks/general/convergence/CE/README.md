# Replay a skate rental counter log

A rink has 72 pairs of rental skates. At the end of a log, the desk needs
the number of pairs on loan and any scan still waiting for confirmation.
Each history is independent. The result tuple contains one integer per
history in input order.

## Counter rules

The state is three times the number of pairs on loan plus a pending code.
Code 0 means idle, 1 means an issue and 2 means a return. The 73 possible
balances give 219 states.

| Event byte | Desk action |
|---|---|
| 0 | Confirm the pending issue or return and clear the scan. An idle confirmation does nothing. |
| 1 | Scan a pair for issue, replacing any pending scan. |
| 2 | Scan a returned pair, replacing any pending scan. |
| 3 | Void the pending scan without changing the balance. |

Confirmation at either stock limit ignores a move beyond the limit and
still clears the scan. There is no event that resets the entire desk.

For example, state 31 means ten pairs out and one pending issue. Events
`0, 2, 3, 1, 0, 2` complete that issue, void a return, issue another pair
and leave a return pending. The final state is 38.

## Workload and manual method

Each seed produces 24 logs. A log alternates 32 to 39 group pickups and
returns. The group transactions bring the balance to 47–64 or 7–16 pairs,
respectively. Between groups, two to five walk-up transactions mix issues,
returns, replacement scans and voids. The log can begin or end with a
pending scan.

The manual implementation replays fewer than 16 bytes directly. Otherwise
it handles a leading confirmation against the initial state. Every later
balance change requires a scan immediately followed by confirmation.
It uses byte searches and counts to group consecutive confirmed moves
in one direction. Applying the stock limit once per group gives the same
balance as applying it after each move. The last event determines the
pending code.

The method uses constant space per log and linear work in the event count.
Frequent direction changes require many short searches. The calculation
assumes a single pending scan and interchangeable pairs. It cannot report
individual skate identities or the number of rejected transactions.

Run `python3 -B check.py` here with CPython 3.10 or later. The checks cover
both seeds, all table transitions, empty histories and batches, stock limits,
irregular scan sequences, input order and saved answers.
