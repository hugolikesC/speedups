# Shuttle ticket dispenser reconciliation

A shuttle runs back and forth between two terminals. Its dispenser feeds
separate strips of preprinted outbound and inbound coupons. Each strip has
a repeating panel of ten positions, numbered 0 through 9. After position 9
the feed continues at position 0 of the next panel. At the end of a log,
the operator needs the selected direction and the next position on each
strip to resume dispensing.

## State and events

The state is `100 * direction + 10 * outbound + inbound`. Direction 0 is
outbound and 1 is inbound. Every integer from 0 through 199 is valid.

| Event | Effect |
|---|---|
| 0 | Issue one coupon for the selected direction. |
| 1 | Issue two coupons for the selected direction. |
| 2 | Sell a return ticket using one coupon from each strip. |
| 3 | Turn at a terminal, switching the selected direction. |
| 4 | Reload both strips at position 0 and select outbound. |

For example, start at 89 and process events 1, 3, 2, 0. The pair sale
wraps the outbound feed to 0. After the turn, the return sale advances
outbound to 1 and wraps inbound to 0. The final single advances inbound
to 1, giving state 111. Turning before the pair sale gives 193 instead.

## Inputs and manual method

`cases(seed)` generates a fixed transition table and 48 to 53 independent
synthetic logs. Each covers two or three operating blocks of 20 to 27
legs with 18 to 33 sales per leg. Return sales are more common outbound.
At each block boundary the shuttle is home and either turns normally or
receives fresh stock with equal probability. The last block can end at
either terminal. There are long runs of sales and turns between reloads.

`special` uses the fixed event meanings. It finds the last reload within
each call. Earlier events cannot affect the answer because a reload maps
all states to zero. With no reload, the supplied initial state applies.
Splitting the remaining events at turns creates alternating directions.
Keeping empty segments preserves consecutive turns and turns at the end.
The method groups segments by direction, counts singles and pairs, adds
each return sale to both feeds and reduces the totals modulo ten. It
returns one integer per log in input order.

Searching, splitting, joining and counting take linear work in the suffix
examined. Temporary storage can also grow linearly with that suffix. The
method requires the stated table and unlimited panel advances. It cannot
recover total stock, revenue or intermediate feed positions. Sales that
alter direction or depend on remaining stock would require different rules.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare full
ordered outputs with stepwise table replay for both seeds, every individual
transition, empty inputs, repeated reloads, turns and panel boundaries.
