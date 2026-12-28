# Restoring a tennis practice scoreboard

A court display reconnects with a saved state and a log of button presses. Restore the current game score and server for each log in input order. The display tracks individual practice games. Set totals, tie-breaks and match results are outside its scope.

## Buttons and states

| Code | Button |
| --- | --- |
| 0 | A wins a point |
| 1 | B wins a point |
| 2 | Start a fresh drill with A serving |
| 3 | Start a fresh drill with B serving |

A player wins a game with at least four points and a lead of two. The display then clears the score and switches server. Either drill button can interrupt a game, clear the score and select the server.

Each state is `18 * server + score`, with server 0 for A and 1 for B. The point levels 0 through 3 display as love, 15, 30 and 40. For levels a and b the score code is `4 * a + b`. Code 15 represents deuce, including later ties. Codes 16 and 17 represent advantage A and advantage B.

For example, start from state 0 and press `1, 1, 3, 0, 1, 0`. The drill restart discards the first two points. B serves and A leads 30 to 15, giving state 27.

## Histories and replay

`cases(seed)` generates 120 independent logs of 280 to 400 presses. Each server is equally likely at the checkpoint. The generator selects love-all directly 40% of the time and otherwise samples all 18 score codes uniformly. A press has a 1 in 120 chance of restarting the drill. A’s chance of winning a rally is drawn between 40% and 60% for each drill. These are synthetic practice logs.

`special` finds the last restart using two backward byte searches. Only rallies can follow it. With no restart it replays the full log from the checkpoint. Where unsigned C integers occupy four bytes, the implementation builds 16 four-rally maps per nonempty batch from the point rows. It pads the lookups for byte translation and uses the same native byte order for keys and input words. Trailing rallies use individual transitions. Other platforms use individual transitions throughout. No maps survive the call.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare chronological table replay, independent point counts and the specialized result.
