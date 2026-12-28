# Daily print allowances for shared office printers

Each department shares an allowance of 200 standard sheets per day. The print queue logs each requested sheet, including requests it declines. The report needs the remaining allowance for each department in input order.

A state is an integer from 0 through 200. This application uses three event codes.

| Code | Event | Change |
| --- | --- | --- |
| 0 | Standard sheet | Spend one unit if available |
| 1 | Large sheet | Spend two units if both are available |
| 2 | Daily renewal | Set the allowance to 200 |

A large sheet cannot use the final unit. Starting at two units, the requests `(0, 1, 1)` leave one. The same requests in the order `(1, 1, 0)` leave zero. With a renewal, `(1, 2, 0)` leaves 199.

## Histories

`cases(seed)` generates 120 independent logs. Each starts with a balance between zero and 200 and contains 288 to 480 sheet requests in runs of up to 12 sheets. Each department has its own chance of choosing large paper per run, from 5% to 35%. Typical daily volume ranges from 96 to 384 requests. The first day may be partial. Later days vary between 75% and 125% of the department’s typical volume, with an explicit renewal at each day boundary. Only raw event bytes and the starting state travel with each history.

## Manual calculation

`special` searches for the last renewal within the call. The remaining requests start with the renewed allowance or, if none occurred, the supplied starting balance. Denote this credit by C. A zero balance stays zero. After C minus one requests at most one unit can remain, so any subsequent standard sheet exhausts it.

Otherwise count one unit per request and one more per large sheet. If demand fits, subtract it. If demand exceeds C by E, a rejection occurred with at most one unit left. For one unit to survive, all rejected sheets must be large and form a suffix. Their total cost must be E plus one, so E must be odd. Conversely, if E is odd and the final `(E + 1) // 2` requests are all large, the preceding demand is exactly C minus one. Every preceding sheet fits and that final unit survives.

The calculation uses bounded byte searches and counts without copying the final day. It depends on the two sheet costs, indivisible requests and full renewals. Refunds, different costs or a request for the individual rejection decisions would need another calculation.

Run `python3 -B check.py` with Python 3.10 or newer. The checker replays the table chronologically and verifies empty and repeated histories, all single transitions, short event combinations and long boundary cases.
